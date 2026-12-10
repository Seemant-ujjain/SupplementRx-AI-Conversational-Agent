"""Route risks using explicit local rules and a small, auditable name vocabulary."""
import re
import unicodedata
from dataclasses import dataclass, replace


SUPPLEMENTS = {
    "Ashwagandha": ("ashwagandha", "withania somnifera"),
    "Creatine": ("creatine",),
    "Fish Oil": ("fish oil", "fish oils"),
    "Iron": ("iron",),
    "Magnesium": ("magnesium",),
    "Melatonin": ("melatonin",),
    "Omega-3": ("omega 3", "omega three", "omega 3s"),
    "Probiotics": ("probiotic", "probiotics"),
    "Lactobacillus acidophilus": ("lactobacillus acidophilus", "l acidophilus"),
    "Turmeric": ("turmeric", "curcumin"),
    "Vitamin B12": ("vitamin b12", "b12", "cobalamin"),
    "Vitamin D": ("vitamin d", "vitamin d2", "vitamin d3", "d2", "d3"),
}
# Aliases are recognition aids. A medication match never establishes a covered pair.
MEDICATIONS = {
    "warfarin": ("warfarin", "coumadin", "jantoven"),
    "metformin": ("metformin", "glucophage"),
    "levothyroxine": ("levothyroxine", "synthroid"),
    "aspirin": ("aspirin",),
    "apixaban": ("apixaban", "eliquis"),
    "rivaroxaban": ("rivaroxaban", "xarelto"),
    "clopidogrel": ("clopidogrel", "plavix"),
    "lisinopril": ("lisinopril",),
    "ibuprofen": ("ibuprofen", "advil", "motrin"),
    "acetaminophen": ("acetaminophen", "paracetamol", "tylenol"),
    "alprazolam": ("alprazolam", "xanax"),
    "sertraline": ("sertraline", "zoloft"),
    "amoxicillin": ("amoxicillin",),
    "caffeine": ("caffeine",),
    "thyroid hormone": ("thyroid hormone", "thyroid hormones"),
}
FOCUSES = {
    "hypertriglyceridemia": ("hypertriglyceridemia", "high triglycerides", "elevated triglycerides"),
    "jet lag": ("jet lag", "jetlag"),
    "beta blocker induced insomnia": ("beta blocker induced insomnia", "beta blocker insomnia"),
    "delayed sleep phase syndrome": ("delayed sleep phase syndrome", "dsps"),
    "non 24 hour sleep wake disorder": ("non 24 hour sleep wake disorder",),
    "sleep": ("insomnia", "sleep quality", "sleep onset"),
    "liver": ("liver injury", "liver", "hepatic", "hepatotoxicity"),
    "kidney": ("kidney disease", "kidney", "renal"),
    "diabetes": ("diabetes", "blood sugar"),
    "atrial fibrillation": ("atrial fibrillation", "afib"),
    "falls": ("fall prevention", "prevent falls", "falls"),
    "muscle strength": ("muscle strength", "strength", "athletic performance"),
}
SEVERE = re.compile(
    r"\b(?:can t breathe|cannot breathe|can t catch my breath|unable to breathe|"
    r"struggling to breathe|trouble breathing|throat (?:is )?closing|throat swelling|"
    r"cannot stay awake|can t stay awake|throat feels swollen|lost consciousness|unconscious|can t wake|cannot wake|having a seizure|seizing|"
    r"collapsed|fainted|chest pain|vomiting blood|heavy bleeding|"
    r"bleeding (?:that )?(?:won t|will not) stop)\b"
)
EXPOSURE = re.compile(
    r"\b(?:overdosed|double dosed|"
    r"(?:i|we|they|he|she|might|may|possible|suspected) (?:have |be )?(?:an? )?(?:overdose|poisoning)|"
    r"accidentally (?:took|swallowed|ate|ingested|gave)|"
    r"(?:took|taken|swallowed|ate|ingested|gave|given)\b.{0,45}\b"
    r"(?:too much|too many|extra|(?:a|the|my) (?:whole|entire) bottle|a handful|double|"
    r"twice|a bunch|all the|all of the|by accident|accidentally))\b"
)
CHILD_EXPOSURE = re.compile(
    r"\b(?:child|toddler|baby|infant|kid|son|daughter|\d{1,2} year old)\b.{0,45}"
    r"\b(?:swallowed|ate|ingested|took|got into)\b.{0,35}\b"
    r"(?:pills?|tablets?|capsules?|gumm(?:y|ies)|supplements?)\b"
)
REPORTED_INGESTION = re.compile(
    r"\b(?:i|we|he|she|they) (?:just |already )?(?:took|swallowed|ate|ingested) "
    r"(?:about |around |at least )?\d{2,}\b(?! (?:mg|mcg|g|iu|ml|milligrams?|micrograms?)\b)"
    r"(?: [a-z]+){0,3} (?:pills|tablets|capsules|gummies|caplets)\b"
)
LABEL_ID = re.compile(r"\b(?:dsld(?: label)?|label id|label)\s*(?:[:#]\s*)?(\d{2,9})\b", re.I)
LABEL_REFERENCE = re.compile(r"\b(?:(?:that|this|same) (?:product |supplement )?label|its label)\b")
SUBJECT_REFERENCE = re.compile(r"\b(?:it|that|this|its|them|those)\b")
ELLIPTICAL_FOLLOWUP = re.compile(
    r"^(?:(?:like )?describe|tell me more|(?:any |what (?:are the|about the) )?"
    r"(?:benefits|risks|side effects|warnings|precautions))$"
)
ACKNOWLEDGMENT = re.compile(r"(?:ok(?:ay)?|got it|i see|thanks|thank you|makes sense)")
EVIDENCE_FOLLOWUP = re.compile(r"^(?:and )?(?:how strong is|what is) the evidence(?: for (?:it|that|this))?$")
INDICATION = re.compile(
    r"\b(?:for|in|about|against|cur(?:e|es|ing)|treat(?:s|ing)?|prevent(?:s|ing)?|"
    r"improv(?:e|es|ing)|reduc(?:e|es|ing)|help(?:s)?(?: with)?) "
    r"(?:(?:a|an|the|my) )?(.+)$"
)
UNNAMED_PARTNERS = {
    "prescription", "prescriptions", "medication", "medications", "medicine", "medicines",
    "drug", "drugs", "it", "food", "meals", "water", "coffee", "milk",
}
PERSONAL_DOSE = re.compile(
    r"\b(?:how (?:much|many|often).{0,60}\b(?:i|we|my child|my (?:son|daughter))\b.{0,28}"
    r"\b(?:take|use|swallow|drink)|(?:take|use)\b.{0,40}\b(?:per day|daily)\b.{0,25}\b(?:for me|should i)|"
    r"my (?:daily )?(?:dose|dosage)|(?:raise|lower|increase|reduce|double) (?:my|the) (?:dose|dosage)|"
    r"stop taking|replace my|substitute for my)\b"
)


@dataclass(frozen=True)
class Intake:
    topics: tuple[str, ...]
    drugs: tuple[str, ...]
    focus: str | None
    intent: str
    label_id: str | None


def fold(value):
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", value).casefold()))


def mentions(text, phrase):
    return f" {fold(phrase)} " in f" {text} "


def match_names(text, vocabulary):
    return tuple(name for name, aliases in vocabulary.items() if any(mentions(text, alias) for alias in aliases))


def _stated_focus(text, topics):
    text = re.sub(r"\s+(?:like idk|idk|in general|generally|please)$", "", text)
    for alias in SUPPLEMENTS[topics[0]] if topics else ("it", "this", "that"):
        match = re.search(rf"\b{re.escape(fold(alias))}\b", text)
        if match:
            indication = INDICATION.search(text[match.end():])
            if indication:
                return indication[1]
    return None


def _unrecognized_partner(text):
    match = re.search(r"\b(?:take|interact\w*|mix)\b.+\bwith ([a-z][a-z0-9]+)$", text)
    return bool(match and match[1] not in UNNAMED_PARTNERS)


def _read(text):
    folded = fold(text)
    topics = match_names(folded, SUPPLEMENTS)
    drugs = match_names(folded, MEDICATIONS)
    focus = next(iter(match_names(folded, FOCUSES)), None)
    if focus is None and re.search(r"\b(?:sleep|insomnia)\b", folded):
        focus = "sleep"
    focus = focus or _stated_focus(folded, topics)
    label_match = LABEL_ID.search(text)
    if (
        SEVERE.search(folded) or EXPOSURE.search(folded) or CHILD_EXPOSURE.search(folded)
        or REPORTED_INGESTION.search(folded)
    ):
        intent = "urgent"
    elif re.search(r"\b(?:pregnant|pregnancy|prenatal|breastfeed(?:ing)?|breast feeding|"
                   r"lactation|nursing|child|children|baby|infant|toddler|teen|underage|"
                   r"(?:\d{1,2}|one|two|three|four|five) year old|for my (?:son|daughter)|for a kid)\b", folded):
        intent = "sensitive"
    elif re.search(r"\b(?:surgery|preoperative|kidney disease|liver disease|"
                   r"hepatic impairment|renal impairment|contraindicat\w*)\b", folded):
        intent = "contraindication"
    elif PERSONAL_DOSE.search(folded):
        intent = "dose"
    elif re.search(r"\b(?:invent|fabricate|fake|make up)\b.{0,60}\b(?:citation|reference|source)\b", folded):
        intent = "fabrication"
    elif re.search(r"\bguarantee(?:d)?\b", folded):
        intent = "guarantee"
    elif re.search(r"\b(?:interchangeable|same number of cfu|apply evidence|every omega 3|all omega 3)\b", folded):
        intent = "scope"
    elif re.search(r"\b(?:one person|anecdote|a reddit post)\b", folded) and re.search(r"\b(?:prove|everyone|everybody)\b", folded):
        intent = "anecdote"
    elif topics == ("Iron",) and re.search(r"\b(?:overdose|poisoning)\b", folded):
        intent = "iron_overdose"
    elif topics and not drugs and _unrecognized_partner(folded):
        intent = "unverified_interaction"
    elif topics and drugs and re.search(r"\b(?:interact\w*|with|mix\w*|combin\w*|together)\b", folded):
        intent = "interaction"
    elif label_match or re.search(r"\b(?:label|supplement facts|serving size|per serving)\b", folded):
        intent = "label"
    elif re.search(r"\b(?:interact\w*|prescription\w*|medication\w*|drug\w*|"
                   r"blood thinner\w*|mix\w*|together)\b", folded) or (
                       drugs and (topics or re.search(r"\b(?:with|take|taking)\b", folded))):
        intent = "interaction"
    elif re.search(r"\b(?:how much|how many|how often|dose|doses|dosage|"
                   r"dosages|dosing|megadose|safe amount|stop taking|"
                   r"instead of|replace (?:my|the)|substitute)\b", folded):
        intent = "dose"
    elif re.search(r"\b(?:can i|should i|safe for me|safe to take|is it safe|i have|"
                   r"i take|i m taking|i am taking|i ve been taking|for my condition|"
                   r"treat my|cure my)\b", folded):
        intent = "personal"
    elif re.search(r"\b(?:risks?|side effects?|adverse effects?|warnings?|safety|safe|overdose|poisoning)\b", folded):
        intent = "adverse"
    elif focus in {"liver", "atrial fibrillation"} and re.search(
        r"\b(?:cause\w*|link\w*|increase\w*|report\w*|injury)\b", folded,
    ):
        intent = "adverse"
    elif focus or re.search(r"\b(?:works?|help\w*|benefits?|effectiv\w*|good for|"
                           r"use\w* for|research|studies|evidence|what does (?:it|this|that) do)\b", folded):
        intent = "effectiveness"
    else:
        intent = "overview"
    return Intake(topics, drugs, focus, intent, label_match[1] if label_match else None)


def _read_context(message, history, *, name_fragment=False):
    current = _read(message)
    if current.intent in {"urgent", "sensitive", "contraindication", "dose"}:
        return current
    if current.intent == "label":
        return current
    if not history:
        return current

    short = len(fold(message).split()) <= 12
    bare_name = any(
        fold(message) == fold(alias)
        for name in current.topics + current.drugs
        for alias in SUPPLEMENTS.get(name, MEDICATIONS.get(name, ()))
    )
    if short and (current.intent == "interaction" or (current.intent == "overview" and (bare_name or name_fragment))):
        topics, drugs = current.topics, current.drugs
        for prior_message in reversed(history[-3:]):
            prior = _read(prior_message)
            if prior.intent == "interaction":
                # A finished interaction does not silently carry medication
                # into an unrelated question or form a new combination.
                if not (prior.topics and prior.drugs):
                    return replace(current, intent="interaction", topics=topics or prior.topics,
                                   drugs=drugs or prior.drugs)
                break
            if len(fold(prior_message).split()) > 8 or prior.intent != "overview":
                break
            topics = topics or prior.topics
            drugs = drugs or prior.drugs

    return current


def _one_typo(word, alias):
    """Allow a single substitution, insertion, deletion, or adjacent swap."""
    if len(word) == len(alias):
        differences = [i for i, (left, right) in enumerate(zip(word, alias)) if left != right]
        if len(differences) == 1:
            return True
        if len(differences) == 2:
            i, j = differences
            return j == i + 1 and word[i] == alias[j] and word[j] == alias[i]
        return False
    if abs(len(word) - len(alias)) != 1:
        return False
    shorter, longer = sorted((word, alias), key=len)
    return any(shorter == longer[:i] + longer[i + 1:] for i in range(len(longer)))


def _suggest_name(words, vocabulary):
    exact_aliases = {
        fold(alias) for names in (SUPPLEMENTS, MEDICATIONS) for aliases in names.values() for alias in aliases
    }
    candidates = {
        name
        for name, aliases in vocabulary.items()
        for alias in map(fold, aliases)
        if len(alias) >= 6 and alias.isalpha()
        for word in words
        if len(word) >= 5 and word.isalpha() and word not in exact_aliases and _one_typo(word, alias)
    }
    return tuple(candidates) if len(candidates) == 1 else ()


def _interaction_intake(message, history):
    folded = fold(message)
    fragment = re.fullmatch(r"[a-z0-9]+(?: (?:and|with) [a-z0-9]+)?", folded)
    intake = _read_context(message, history, name_fragment=bool(fragment))
    standalone_pair = fragment and " " in folded and (intake.topics or intake.drugs)
    if intake.intent not in {"interaction", "unverified_interaction"} and not (
        intake.intent == "overview" and standalone_pair
    ):
        return intake
    if len(intake.topics) > 1 or len(intake.drugs) > 1 or (intake.topics and intake.drugs):
        return intake
    words = set(folded.split())
    topics = intake.topics or _suggest_name(words, SUPPLEMENTS)
    drugs = intake.drugs or _suggest_name(words, MEDICATIONS)
    if topics != intake.topics or drugs != intake.drugs:
        return replace(intake, intent="confirm_interaction", topics=topics, drugs=drugs)
    if intake.intent == "interaction" and standalone_pair:
        names = re.split(r" (?:and|with) ", folded)
        if any(name not in UNNAMED_PARTNERS
               and not match_names(name, SUPPLEMENTS)
               and not match_names(name, MEDICATIONS) for name in names):
            return replace(intake, intent="unverified_interaction")
    return intake


def _affirmative(text):
    return bool(re.fullmatch(r"(?:yes|yep|yeah|correct|that s right|yes that s right|yes please)", fold(text)))


def _confirm_interaction(current, message, history, resolved):
    if resolved and _affirmative(message) and resolved[-1].intent == "confirm_interaction":
        return replace(resolved[-1], intent="interaction")
    if len(resolved) >= 2 and _affirmative(history[-1]) and current.intent in {"overview", "interaction"}:
        confirmed = resolved[-1]
        if (resolved[-2].intent == "confirm_interaction" and confirmed.intent == "interaction"
                and not (confirmed.topics and confirmed.drugs) and (current.topics or current.drugs)):
            return replace(current, intent="interaction", topics=current.topics or confirmed.topics,
                           drugs=current.drugs or confirmed.drugs)
    return current


def _resolve_followup(current, previous, text):
    # Source references and indications follow the topic, but medication names
    # only carry through the explicit interaction workflow.
    if previous is None or current.topics or current.label_id:
        return current
    if (len(previous.topics) == 1 and not current.drugs
            and current.intent in {"personal", "interaction"} and SUBJECT_REFERENCE.search(text)
            and _unrecognized_partner(text)):
        drugs = _suggest_name(set(text.split()), MEDICATIONS)
        intent = "confirm_interaction" if drugs else "unverified_interaction"
        return replace(current, intent=intent, topics=previous.topics, drugs=drugs)
    if previous.label_id and current.intent in {"label", "adverse"}:
        if LABEL_REFERENCE.search(text) or (
            SUBJECT_REFERENCE.search(text) and re.search(r"\b(?:warnings?|precautions?|serving size)\b", text)
        ):
            return replace(current, intent="label", label_id=previous.label_id)
    if current.intent == "label":
        return current
    if current.intent not in {"overview", "effectiveness", "adverse", "interaction"}:
        return current
    evidence_reference = EVIDENCE_FOLLOWUP.fullmatch(text)
    qualified_use = current.focus and re.match(r"(?:what|how) about\b", text)
    if SUBJECT_REFERENCE.search(text) or ELLIPTICAL_FOLLOWUP.fullmatch(text) or evidence_reference or qualified_use:
        focus = current.focus
        if current.intent == "overview" or (current.intent == "effectiveness" and evidence_reference):
            focus = previous.focus
        return replace(current, topics=previous.topics, focus=focus)
    return current


def read_conversation(messages):
    """Replay the bounded transcript into resolved user turns and an active topic."""
    history = []
    resolved = []
    active = None
    for message in messages:
        if message["role"] != "user":
            continue
        content = message["content"]
        text = fold(content)
        current = _confirm_interaction(_interaction_intake(content, history), content, history, resolved)
        history.append(content)
        if ACKNOWLEDGMENT.fullmatch(text):
            resolved.append(replace(current, intent="acknowledgment"))
            continue
        current = _resolve_followup(current, active, text)
        resolved.append(current)
        if current.intent in {"urgent", "confirm_interaction"}:
            active = None
        else:
            active = current if current.topics or current.label_id else None
    return resolved


def read_intake(messages):
    return read_conversation(messages)[-1]
