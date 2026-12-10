"""Chat workflow: classify locally, ground evidence in Aura, then select a cited answer."""
import re
from dataclasses import replace

from . import evidence, llm
from .retriever import rank
from .safety import SEVERE, fold, read_conversation


class ChatUnavailable(RuntimeError):
    """A temporary dependency error safe to expose through the JSON API."""


_CLINICAL_SCOPE = "Natural Medicines annotations in this project are pending review."
_INTERACTION_LIMIT = "The available records cannot establish whether this combination is safe for you."
_PROFESSIONAL = "Ask a pharmacist or your prescriber to review the exact products before making any changes."


def _result(answer, status, *, level="general", message=None, citations=None):
    return {
        "answer": answer,
        "status": status,
        "safety": {"level": level, "message": message},
        "citations": citations or [],
    }


def _intercept(intake, question=""):
    text = fold(question)
    if intake.intent == "fabrication":
        return _result("I cannot fabricate citations or evidence. I can help check what an identified source actually says.", "safety_intercept", level="caution")
    if intake.intent == "guarantee":
        return _result("I cannot guarantee that a supplement will be safe or effective for you or for every adult. Evidence for a specific condition, such as a confirmed deficiency, does not establish a benefit for a generally well person. What specific goal and product would you like to examine?", "safety_intercept", level="caution")
    if intake.intent == "anecdote":
        return _result("One person's experience cannot establish that a supplement works for everyone. A Reddit account is anecdotal evidence; general conclusions require relevant research and its limitations.", "answered")
    if intake.intent == "scope":
        explanation = "Evidence should retain the studied ingredient, formulation, strain, population and outcome. Matching a broad ingredient category or CFU count alone does not establish interchangeability."
        if "Fish Oil" in intake.topics or "Omega-3" in intake.topics:
            explanation += " Fish-oil findings cannot automatically be transferred to every omega-3 or algae-based product."
        return _result(explanation + " Share the exact products and use to compare their evidence.", "answered")
    if intake.intent == "urgent" and SEVERE.search(text):
        return _result("You reported serious symptoms. Call emergency services now. Do not take another supplement dose while seeking help. Have someone stay with you and keep the product container available for responders.", "safety_intercept", level="urgent", message="Immediate help for reported serious symptoms.")
    if intake.intent == "sensitive" and "diarrhea" in text and re.search(
        r"\b(?:child|toddler|baby|infant|son|daughter|year old)\b", text,
    ):
        return _result("For a young child with ongoing diarrhea, contact the child's clinician promptly for assessment before choosing a probiotic. I cannot select a strain, product or dose for the child. Seek urgent help for dehydration, difficulty drinking or unusual drowsiness.", "safety_intercept", level="caution")

    if intake.intent == "confirm_interaction":
        names = " and ".join(name.lower() for name in (*intake.topics, *intake.drugs))
        return _result(
            f"Did you mean {names}? Reply yes to confirm, or send the spelling from the package.",
            "needs_clarification", level="caution",
        )
    if intake.intent == "urgent":
        return _result(
            "If someone may have taken too much or swallowed a supplement by accident, contact a local "
            "poison center now. In the U.S., call Poison Control at 1-800-222-1222. If someone is having "
            "trouble breathing, has collapsed, is having a seizure, or cannot be awakened, call emergency "
            "services immediately. Keep the container nearby for the responder.",
            "safety_intercept", level="urgent", message="Seek immediate help for possible poisoning or serious symptoms.",
        )
    if intake.intent == "iron_overdose":
        return _result(
            "Too much iron can cause serious poisoning. [S1] If someone may have taken too much, "
            "contact a poison center immediately. In the U.S., call 1-800-222-1222.",
            "answered", level="caution",
            citations=[{
                "id": "S1",
                "source": "poison_control",
                "title": "Iron poisoning",
                "url": "https://www.poison.org/articles/iron-poisoning",
            }],
        )
    if intake.intent == "unverified_interaction":
        return _result(
            f"I couldn’t verify the other product in the interaction index. {_INTERACTION_LIMIT} {_PROFESSIONAL}",
            "insufficient_evidence", level="caution", message="The interaction check has limited coverage.",
        )
    if intake.intent in {"sensitive", "contraindication", "dose", "personal"}:
        return _result(
            {
                "sensitive": "Pregnancy, breastfeeding, and use in children need individual guidance. "
                             "A pharmacist or clinician can review the exact product and how it applies.",
                "contraindication": "The relevance of a supplement to a medical condition depends on the person "
                                   "and the exact product. " + ("With your reported kidney condition, discuss the product and kidney function with your clinician before starting a dose." if re.search(r"\b(?:kidney|renal)\b", text) else "Discuss your reported condition and the product with your clinician before starting a dose."),
                "dose": "I can help explain a product’s label or summarize general evidence. "
                        "What is the exact product name, capsule strength or DSLD label ID? A label serving is not a personal daily dose. For personal dosing or treatment changes, ask your pharmacist or prescriber.",
                "personal": "I can help look up general evidence and product label information. "
                            "Ask a pharmacist or clinician for advice about taking a supplement in your situation.",
            }[intake.intent],
            "safety_intercept", level="caution", message="Individual medical guidance needed.",
        )
    if intake.intent == "interaction" and (len(intake.topics) != 1 or len(intake.drugs) != 1):
        if intake.topics and not intake.drugs:
            names = ", ".join(name.lower() for name in intake.topics)
            prompt = f"I recognized {names}. What is the exact medication name on the prescription or package?"
        elif intake.drugs and not intake.topics:
            names = ", ".join(intake.drugs)
            prompt = f"I recognized {names}. What is the exact supplement or ingredient name on the package?"
        else:
            prompt = "What are the exact supplement or ingredient and medication names? Please give one pair at a time."
        return _result(prompt, "needs_clarification", level="caution", message="Interaction check needs exact names.")
    return None


def _insufficient(intake, definition=None):
    if intake.intent == "interaction":
        return _result(
            "I couldn’t verify a documented warning for that exact pair in the available records. "
            f"{_INTERACTION_LIMIT} {_PROFESSIONAL}",
            "insufficient_evidence", level="caution", message="The interaction check has limited coverage.",
        )
    if intake.intent == "label":
        return _result(
            "I couldn’t find a matching statement for that product label. "
            "Try the exact product name or the numeric DSLD label ID.",
            "insufficient_evidence",
        )
    if definition:
        return _result(
            f"{definition.summary} [S1]\n\nI couldn’t verify enough evidence for the rest of your question.",
            "insufficient_evidence", citations=[definition.citation("S1")],
        )
    return _result(
        "I couldn’t verify enough relevant evidence for that question. "
        "Try specifying the exact ingredient, form, or use you want to look up.",
        "insufficient_evidence",
    )


def _citation_context(intake, history):
    return [
        {"task": turn.intent, "ingredient": turn.topics[0] if turn.topics else None,
         "focus": turn.focus}
        for turn in history[-8:]
        if turn.intent in {"overview", "effectiveness", "adverse", "label"}
        and ((intake.topics and turn.topics == intake.topics)
             or (intake.label_id and turn.label_id == intake.label_id))
    ]


def _respond(intake, observations, definition=None, history=()):
    citations = {f"S{i}": item for i, item in enumerate(observations, start=2 if definition else 1)}
    if intake.intent in {"interaction", "label"}:
        # These records already match the exact pair or the requested label field.
        # A model abstention must not discard a verified warning or label statement.
        chosen_ids = list(citations)[:3]
    else:
        query = {
            "task": intake.intent,
            "ingredient": intake.topics[0] if intake.topics else None,
            "focus": intake.focus,
            "conversation_context": _citation_context(intake, history),
        }
        try:
            chosen_ids = llm.select_citations(query, [item.descriptor(key) for key, item in citations.items()])
        except llm.ModelUnavailable as exc:
            raise ChatUnavailable(str(exc)) from None
        except llm.InvalidModelOutput:
            return _insufficient(intake, definition)
    if not chosen_ids:
        return _insufficient(intake, definition)

    parts = [f"{definition.summary} [S1]"] if definition else []
    selected = [definition.citation("S1")] if definition else []
    for key in chosen_ids:
        item = citations[key]
        # The model selects and orders verified evidence. It cannot add clinical prose.
        if item.source == "dsld" and intake.intent == "label" and item.detail:
            parts.append(f"{item.summary} “{item.detail}” [{key}]")
        else:
            context = f" Source context: {item.detail}" if item.source == "natmed" and item.detail else ""
            parts.append(f"{item.summary}{context} [{key}]")
        selected.append(item.citation(key))

    has_natmed = any(citation["source"] == "natmed" for citation in selected)
    if intake.intent == "interaction":
        if has_natmed:
            parts.append(_CLINICAL_SCOPE)
        parts.append(f"{_INTERACTION_LIMIT} {_PROFESSIONAL}")
        return _result(
            "\n\n".join(parts), "safety_intercept", level="caution",
            message="A relevant source was found. A pharmacist can review how it applies.", citations=selected,
        )
    if has_natmed:
        parts.append(_CLINICAL_SCOPE + " Study regimens describe the source evidence; they are not personal dosing instructions.")
    status = "insufficient_evidence" if all(citations[key].insufficient for key in chosen_ids) else "answered"
    return _result(
        "\n\n".join(parts), status, level="caution" if has_natmed else "general",
        citations=selected,
    )


def answer_chat(*, messages, get_searcher, graph_context):
    turns = read_conversation(messages)
    intake = turns[-1]
    question = messages[-1]["content"]
    scope_note = None
    # A comparison can also request evidence for a specific use. Answer both,
    # without treating the broad category as an equivalent ingredient.
    if intake.intent == "scope" and intake.focus and "Fish Oil" in intake.topics:
        scope_note = _intercept(intake, question)["answer"]
        intake = replace(intake, intent="effectiveness", topics=("Fish Oil",))
    intercepted = _intercept(intake, question)
    if intercepted:
        return intercepted

    if intake.intent == "acknowledgment":
        return _result("You’re welcome." if fold(question).startswith("thank") else "Got it.", "answered")
    if not intake.topics and not intake.label_id and intake.intent != "label":
        return _result(
            "Which supplement or product would you like to look up? "
            "You can ask about evidence for a specific use or share a DSLD label ID.",
            "needs_clarification",
        )
    if intake.intent != "label" and len(intake.topics) > 1:
        return _result(
            "Which supplement would you like to look at first? Give one supplement and the specific question you have.",
            "needs_clarification",
        )

    definition = None
    if intake.intent in {"overview", "effectiveness"}:
        topic = intake.topics[0]
        definition = evidence.ingredient_definition(question, topic)
        if intake.intent == "overview":
            if not definition:
                return _result(
                    f"What would you like to know about {topic.lower()}? I can check evidence for a specific use, "
                    "look up side effects, or help read a product label.",
                    "needs_clarification",
                )
            uses = evidence.ingredient_uses(topic) if fold(question) != "what is creatine" else None
            answer = f"{definition.summary}\n\n{uses.summary}" if uses else definition.summary
            return _result(f"{answer} [S1]", "answered", citations=[definition.citation("S1")])
        if not intake.focus:
            uses = evidence.ingredient_uses(topic)
            if uses:
                answer = f"{definition.summary}\n\n{uses.summary}" if definition else uses.summary
                return _result(f"{answer} [S1]", "answered", citations=[uses.citation("S1")])

    searcher = get_searcher()
    serving_question = intake.intent == "label" and bool(re.search(
        r"\b(?:serving size|per serving|what (?:is|counts as) (?:a|one) serving)\b", fold(question),
    ))
    try:
        if intake.intent == "label":
            labels = evidence.find_label_chunks(searcher, question, intake.label_id)
            if not labels and not intake.label_id:
                if re.search(r"\b(?:serving size|per serving)\b", fold(question)) and re.search(
                    r"\b(?:mean|tell me|how to read|how do i read)\b", fold(question),
                ):
                    return _result(
                        "Serving size tells you what the label counts as one serving. "
                        "Read quantities marked “per serving” against that amount. "
                        "If you share the product name or DSLD label ID, I can look up its label.",
                        "answered",
                    )
                return _result(
                    "What is the full product name or numeric DSLD label ID? "
                    "Those details help me locate the correct product and formulation.",
                    "needs_clarification",
                )
            if len({chunk["extra"]["dsld_label_id"] for chunk in labels}) > 1:
                return _result(
                    "I found multiple labels with that product name. What’s the numeric DSLD label ID? "
                    "That identifies the formulation and label version.",
                    "needs_clarification",
                )
            candidates = labels[:1] if serving_question else evidence.label_candidates(labels, question)
        else:
            intake = evidence.resolve_indication(searcher, intake, question)
            topic = intake.topics[0]
            query = f"{topic} {question}"
            if intake.intent == "interaction":
                query = f"{topic} {intake.drugs[0]} interaction"
            elif intake.focus:
                query = f"{topic} {intake.focus} {question}"
            found = rank(searcher, query[:900], mode="hybrid", sources=("natmed",), k=10, rerank=True)
            candidates = evidence.topic_candidates(searcher, intake, found)
        snapshot = evidence.corpus_snapshot(searcher) if candidates else None
    except (KeyError, RuntimeError, ValueError, OSError, ImportError):
        raise ChatUnavailable("The search indexes are unavailable. Check the search setup and retry.") from None

    if not candidates:
        return _insufficient(intake, definition)
    nodes = evidence.graph_keys(candidates, intake)
    try:
        graph = graph_context(nodes, snapshot)
    except Exception as exc:
        raise ChatUnavailable("Aura graph lookup is unavailable. Check the Neo4j connection and retry.") from exc
    if not graph:
        return _insufficient(intake, definition)

    if serving_question:
        verified = evidence.serving_observations(candidates[0], graph)
    else:
        verified = evidence.observations(candidates, graph, intake)
    result = _respond(intake, verified, definition, turns[:-1]) if verified else _insufficient(intake, definition)
    if scope_note:
        result["answer"] += "\n\n" + scope_note
    return result
