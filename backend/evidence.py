"""Build short, source-attributed observations from pinned search and graph records."""
import json
import re
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from .safety import FOCUSES, MEDICATIONS, fold, mentions


ROOT = Path(__file__).resolve().parent
CANDIDATES = 8
MAX_GRAPH_IDS = 24

EFFECTIVENESS = {
    "EFFECTIVE": "effective",
    "LIKELY EFFECTIVE": "likely effective",
    "POSSIBLY EFFECTIVE": "possibly effective",
    "INEFFECTIVE": "ineffective",
    "LIKELY INEFFECTIVE": "likely ineffective",
    "POSSIBLY INEFFECTIVE": "possibly ineffective",
    "INSUFFICIENT RELIABLE EVIDENCE TO RATE": "insufficient evidence",
}
INTERACTION_SECTIONS = {"interactions with drugs", "interactions with supplements", "nutrient depletions"}
NIH_EXERCISE_TITLE = "NIH fact sheet on exercise and athletic performance supplements"
NIH_EXERCISE_URL = "https://ods.od.nih.gov/factsheets/ExerciseAndAthleticPerformance-Consumer/"


@dataclass(frozen=True)
class Observation:
    source: str
    title: str
    url: str | None
    node_id: str | None
    review_status: str | None
    summary: str
    detail: str | None = None
    label_id: str | None = None
    insufficient: bool = False

    def citation(self, citation_id):
        return {
            "id": citation_id,
            "source": self.source,
            "title": self.title,
            "url": self.url,
            "excerpt": self.detail,
            "kg_node_id": self.node_id,
            "review_status": self.review_status,
            "label_id": self.label_id,
        }

    def descriptor(self, citation_id):
        # Pass observations, not original NatMed passages, to the model.
        return {"id": citation_id, "source": self.source, "title": self.title, "fact": self.summary}


def ingredient_definition(question, topic):
    asks_definition = re.search(r"\bwhat is creatine(?=\s*(?:$|[?,.;]|\band\b))", question, re.I)
    asks_description = re.search(r"\b(?:describe|explain|tell me more|tell me about)\b", fold(question))
    if topic != "Creatine" or not (asks_definition or asks_description or fold(question) == "creatine"):
        return None
    return Observation(
        source="nih_ods",
        title=NIH_EXERCISE_TITLE,
        url=NIH_EXERCISE_URL,
        node_id=None,
        review_status=None,
        summary="Creatine is a compound the body makes and gets from some foods. Muscles store it and use it to supply energy for short bursts of intense activity.",
    )


def ingredient_uses(topic):
    if topic == "Creatine":
        return Observation(
            source="nih_ods",
            title=NIH_EXERCISE_TITLE,
            url=NIH_EXERCISE_URL,
            node_id=None,
            review_status=None,
            summary=(
                "Creatine supplements can improve strength and power, especially in activities with repeated "
                "bursts of intense effort, such as weightlifting or sprinting. Benefits vary from person to person. "
                "It appears to offer little benefit for endurance activities such as distance running."
            ),
        )
    return None


@lru_cache(maxsize=8)
def _read_snapshot(path):
    return json.loads(path.read_text())["graph"]["manifest_sha256"]


def corpus_snapshot(searcher):
    manifest = ROOT / searcher.manifest["corpus"] / "corpus_manifest.json"
    return _read_snapshot(manifest)


def _medication_heading_matches(heading, medication):
    # Headings with additional named partners are not license to infer a drug-class match.
    return any(mentions(fold(heading or ""), alias) for alias in MEDICATIONS[medication])


def _focus_matches(indication, focus):
    normalized = fold(indication or "")
    if focus == "sleep":
        return normalized in FOCUSES["sleep"]
    return not focus or any(mentions(normalized, term) for term in FOCUSES.get(focus, (focus,)))


def _claim_keys(chunks, intake):
    for chunk in chunks:
        linked = (chunk.get("extra") or {}).get("linked_claims", [])
        for claim in linked:
            if intake.intent == "interaction":
                accepts = claim["claim_type"] == "interaction" and _medication_heading_matches(
                    claim.get("heading"), intake.drugs[0],
                )
            elif intake.intent == "effectiveness":
                accepts = claim["claim_type"] == "effectiveness" and _focus_matches(
                    claim.get("heading"), intake.focus,
                )
            elif intake.intent == "adverse":
                accepts = claim["claim_type"] == "adverse_effect" and _focus_matches(
                    claim.get("heading"), intake.focus,
                )
            else:
                accepts = False
            if accepts:
                yield claim["claim_id"]


def graph_keys(chunks, intake):
    anchor_ids = [c.get("kg_node_id") for c in chunks]
    claims = list(_claim_keys(chunks, intake))
    parent_ids = [c.get("parent_node_id") for c in chunks]
    return list(dict.fromkeys(value for value in anchor_ids + claims + parent_ids if value))[:MAX_GRAPH_IDS]


def _paragraph(text, limit=480):
    text = " ".join(text.split())
    if len(text) > limit:
        return text[:limit + 1].rsplit(" ", 1)[0].rstrip(".,;:") + "…"
    return text


def _natmed_url(chunk):
    url = chunk.get("source_url") or ""
    link = urlsplit(url)
    if link.scheme == "https" and link.hostname == "naturalmedicines.therapeuticresearch.com":
        return url
    return None


def _verified_node(chunk, graph):
    node = graph.get(chunk.get("kg_node_id"))
    if node and set(node.get("evidence_ids", ())) & set(chunk.get("evidence_ids", ())):
        return node
    return None


def _claims(chunk, graph, intake):
    for key in _claim_keys([chunk], intake):
        claim = graph.get(key, {})
        fields = claim.get("clinical_fields") or {}
        if fields and "SUPPORTED_BY_EXCERPT" in {
            edge.get("relationship_type") for edge in claim.get("relationships", ())
        }:
            yield key, claim, fields


def _clinical_observation(chunk, graph, intake):
    if not _verified_node(chunk, graph):
        return
    title = chunk["title"]
    url = _natmed_url(chunk)
    for key, claim, fields in _claims(chunk, graph, intake):
        ingredient = fields.get("ingredient_name")
        if ingredient and fold(ingredient) != fold(title):
            continue
        review = claim.get("review_state") or "pending"
        summary = None
        insufficient = False
        if intake.intent == "interaction" and fields.get("claim_type") == "interaction":
            medication = intake.drugs[0]
            partner = fields.get("interaction_partner", "")
            occurrence = fields.get("interaction_status")
            if _medication_heading_matches(partner, medication):
                summary = f"The Natural Medicines reference records a potential interaction between {title} and {medication}."
                # The warning is a specific source observation, not a class-wide or personalized check.
                if title == "Turmeric" and medication == "warfarin" and re.search(
                    r"\b(?:bleeding|hemorrhage)\b", chunk["index_text"], re.I,
                ):
                    summary = (
                        "The Natural Medicines reference flags a possible turmeric–warfarin interaction "
                        "and describes a bleeding concern."
                    )
        elif intake.intent == "effectiveness" and fields.get("claim_type") == "effectiveness":
            indication = fields.get("indication") or ""
            rating = EFFECTIVENESS.get(fields.get("effectiveness_rating"))
            if indication and rating and _focus_matches(indication, intake.focus):
                subject = f"{title} for {_paragraph(indication, 115).rstrip('.')}"
                if rating == "insufficient evidence":
                    summary = f"The Natural Medicines reference found too little reliable evidence to rate {subject}."
                    insufficient = True
                else:
                    summary = f"The Natural Medicines reference rates {subject} as {rating}."
        elif intake.intent == "adverse" and fields.get("claim_type") == "adverse_effect":
            category = fields.get("adverse_effect_category")
            if category and _focus_matches(category, intake.focus):
                subject = _paragraph(category, 95).lower()
                if "adverse effects" not in subject:
                    subject = f"{subject} adverse effects"
                summary = f"The Natural Medicines reference discusses {subject} for {title}."
                if title == "Ashwagandha" and category in {"Hepatic", "Most Common Adverse Effects"}:
                    # Two scoped observations pinned to matching categories and passages.
                    source_text = fold(chunk["index_text"])
                    if category == "Hepatic" and mentions(source_text, "liver injury"):
                        summary = "The Natural Medicines monograph describes reports of liver injury associated with ashwagandha."
                    elif category == "Most Common Adverse Effects" and all(
                        mentions(source_text, term) for term in ("nausea", "diarrhea", "vomiting")
                    ):
                        summary = "The Natural Medicines monograph lists nausea, diarrhea, and vomiting among adverse effects of ashwagandha."
        if summary:
            qualifiers = [fields.get(key) for key in ("ingredient_formulation", "ingredient_strain", "population")]
            if any(qualifiers):
                scope = ", ".join(_paragraph(value, 85).rstrip(".") for value in qualifiers if value)
                summary += f" Scope recorded in the source: {scope}."
            if intake.intent == "interaction":
                rating = fields.get("interaction_rating")
                summary += f" Recorded interaction rating: {rating}." if rating else " No structured interaction rating is recorded."
            detail = source_context(claim.get("source_context", ""))
            yield Observation("natmed", title, url, key, review, summary, detail=detail, insufficient=insufficient)

    if intake.intent == "interaction":
        medication = intake.drugs[0]
        headings = (chunk.get("extra") or {}).get("headings", ())
        if chunk.get("section") == "nutrient depletions" and any(
            _medication_heading_matches(heading.get("heading"), medication) for heading in headings
        ) and medication == "metformin" and title == "Vitamin B12":
            yield Observation(
                "natmed", title, url, chunk["kg_node_id"], "pending",
                "The Natural Medicines reference discusses metformin in its section on vitamin B12 depletion.",
            )


def _label_observation(chunk, graph, intake):
    node = _verified_node(chunk, graph)
    if not node:
        return
    source = chunk.get("extra") or {}
    label = source.get("dsld_label_id")
    title = chunk.get("title")
    section = chunk.get("section")
    if not label or not title or not section or not str(label).isdigit():
        return
    excerpt = _paragraph(chunk["index_text"])
    if not excerpt:
        return
    archive = " (listed as off market)" if source.get("off_market") else ""
    summary = f"The label for {title}{archive} lists this under {section.lower()}."
    yield Observation(
        "dsld", title, f"https://dsld.od.nih.gov/label/{label}", node["id"],
        "product_label", summary, excerpt, str(label),
    )


def serving_observations(chunk, graph):
    """Use the declared Supplement Facts serving, without quoting directions."""
    product = graph.get(chunk["parent_node_id"], {})
    source = chunk["extra"]
    label = str(source["dsld_label_id"])
    title = chunk["title"]
    archived = " The database lists this product as off market." if source.get("off_market") else ""
    observations = []
    for edge in product.get("relationships", ()):
        if edge.get("relationship_type") != "DECLARES_SERVING" or edge.get("direction") != "out":
            continue
        serving = edge.get("serving_fields") or {}
        lo, hi, unit = serving.get("minQuantity"), serving.get("maxQuantity"), serving.get("unit")
        if serving.get("inSFB") is not True or lo is None or hi is None or not unit:
            continue
        quantity = f"{lo:g}" if lo == hi else f"{lo:g}–{hi:g}"
        singular = lo == hi == 1
        unit = unit.strip().lower().replace("(s)", "" if singular else "s")
        summary = f"The Supplement Facts for {title} list a serving size of {quantity} {unit}.{archived}"
        observations.append(Observation(
            "dsld", title, f"https://dsld.od.nih.gov/label/{label}", edge["other_id"],
            "product_label", summary, label_id=label,
        ))
    return observations


def observations(candidates, graph, intake):
    seen = set()
    selected = []
    for chunk in candidates:
        produce = _clinical_observation if chunk["source"] == "natmed" else _label_observation
        for observation in produce(chunk, graph, intake):
            # A claim can overlap two source chunks and appear twice in search.
            key = (observation.source, observation.summary, observation.label_id, observation.detail)
            if key not in seen:
                seen.add(key)
                selected.append(observation)
    return selected[:CANDIDATES]


def find_label_chunks(searcher, message, label_id=None):
    chunks = getattr(searcher, "chunks", {}).get("dsld", ())
    normalized = fold(message)
    matched = []
    for chunk in chunks:
        title = chunk.get("title") or ""
        source = chunk.get("extra") or {}
        if label_id:
            matches = str(source.get("dsld_label_id")) == label_id
        else:
            matches = len(fold(title).split()) >= 2 and mentions(normalized, title)
        if matches:
            matched.append(chunk)
    if not matched:
        return []
    longest = max(len(fold(chunk["title"])) for chunk in matched)
    return [chunk for chunk in matched if len(fold(chunk["title"])) == longest]


def label_candidates(chunks, message):
    normalized = fold(message)
    warnings = bool(re.search(r"\b(?:warn\w*|precaution\w*|risk\w*|safety)\b", normalized))
    directions = bool(re.search(r"\b(?:serving|directions|usage|dose)\b", normalized))

    def score(chunk):
        section = chunk.get("section") or ""
        if warnings:
            return 0 if section.startswith("Precautions") else 3
        if directions:
            return 0 if section.startswith("Suggested/Recommended/Usage") else 3
        if section.startswith(("Suggested/Recommended/Usage", "Precautions")):
            return 0
        return 1 if section == "Formula re: Contains" else 3

    return [chunk for chunk in sorted(chunks, key=score) if score(chunk) < 3][:CANDIDATES]


def topic_candidates(searcher, intake, found):
    topic = intake.topics[0]
    # The graph's Omega-3/Probiotics topics include narrower monographs. Match
    # the source's own scope so those findings are never generalized to the class.
    candidates = [
        result["chunk"] for result in found.get("natmed", ())
        if fold(result["chunk"].get("title") or "") == fold(topic)
    ]
    all_matching = [
        chunk for chunk in getattr(searcher, "chunks", {}).get("natmed", ())
        if fold(chunk.get("title") or "") == fold(topic)
    ]
    if intake.intent == "interaction":
        medication = intake.drugs[0]

        def related(chunk):
            return chunk.get("section") in INTERACTION_SECTIONS and any(
                _medication_heading_matches(heading.get("heading"), medication)
                for heading in (chunk.get("extra") or {}).get("headings", ())
            )

        candidates = [chunk for chunk in candidates + all_matching if related(chunk)]
    elif intake.intent == "effectiveness":
        def relevant(chunk):
            return chunk.get("section") == "effectiveness" and any(
                heading.get("rating") and _focus_matches(heading.get("heading"), intake.focus)
                for heading in (chunk.get("extra") or {}).get("headings", ())
            )

        candidates = [chunk for chunk in candidates if relevant(chunk)]
        if intake.focus:
            candidates.extend(chunk for chunk in all_matching if relevant(chunk))
    elif intake.intent == "adverse":
        candidates = [chunk for chunk in candidates if chunk.get("section") == "adverse effects"]

    unique = {}
    for chunk in candidates:
        unique.setdefault(chunk["chunk_id"], chunk)
    return list(unique.values())[:CANDIDATES]


def resolve_indication(searcher, intake, question):
    """Resolve exact source headings, longest first, without broadening unknown uses."""
    if intake.intent != "effectiveness" or not intake.topics:
        return intake
    text = fold(question)
    headings = {
        fold(h.get("heading") or "")
        for chunk in getattr(searcher, "chunks", {}).get("natmed", ())
        if fold(chunk.get("title") or "") == fold(intake.topics[0]) and chunk.get("section") == "effectiveness"
        for h in (chunk.get("extra") or {}).get("headings", ())
        if h.get("rating")
    }
    matches = sorted((h for h in headings if h and mentions(text, h)), key=len, reverse=True)
    if matches:
        return replace(intake, focus=matches[0])
    return intake


def source_context(text):
    """Extract consecutive descriptive sentences, retaining study scope and uncertainty.

    Kept local to the response and excluded from the LLM selection descriptor.
    Missing source context remains missing rather than being generated.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    sentences = [s.strip() for line in lines for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", line)]
    # Keep study context in source order, including formulation and population.
    # Never cherry-pick only dose-free positive findings from a mixed paragraph.
    prose = [s for s in sentences if len(s.split()) >= 8 and len(s) <= 1100
             and not re.match(r"(?:take|use|administer|advise|recommend)\b", s, re.I)]
    selected = []
    for sentence in prose[:4]:
        if sum(map(len, selected)) + len(sentence) > 2400:
            break
        selected.append(sentence)
    context = " ".join(selected)
    # Numerical regimens are not needed for these evidence summaries. Explicit
    # omissions retain the finding and formulation without reproducing disputed
    # source doses or presenting trial regimens as recommendations.
    context = re.sub(
        r"\b\d+(?:[.,]\d+)?(?:[-–]\d+(?:\.\d+)?)?\s*"
        r"(?:mg|mcg|micrograms?|grams?|g|mL|IU|capsules?|tablets?)\b(?:/[A-Za-z]+)?",
        "[quantity omitted]", context, flags=re.I,
    )
    return context or None
