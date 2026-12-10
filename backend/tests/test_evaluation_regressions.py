import unittest
from types import SimpleNamespace
from backend import evidence, chat
from backend.safety import read_intake, Intake

class EvaluationRegressions(unittest.TestCase):
    def intake(self, text):
        return read_intake([{"role": "user", "content": text}])

    def test_source_heading_resolution_and_unknown_use(self):
        searcher = SimpleNamespace(chunks={"natmed": [{"title": "Ashwagandha", "section": "effectiveness", "extra": {"headings": [{"heading": "Hypothyroidism.", "rating": "INSUFFICIENT"}, {"heading": "Rheumatoid arthritis.", "rating": "INSUFFICIENT"}]}}]})
        for condition in ("hypothyroidism", "rheumatoid arthritis"):
            question = f"What is the evidence for ashwagandha in {condition}?"
            resolved = evidence.resolve_indication(searcher, self.intake(question), question)
            self.assertEqual(resolved.focus, condition)
            self.assertFalse(evidence._focus_matches("Insomnia", resolved.focus))
        unknown = self.intake("Does ashwagandha cure an alien disease?")
        self.assertFalse(evidence._focus_matches("Insomnia", unknown.focus))

    def test_class_interaction_and_combination_evidence_routing(self):
        i = self.intake("What interaction does ashwagandha have with thyroid hormones?")
        self.assertEqual((i.intent, i.drugs), ("interaction", ("thyroid hormone",)))
        i = self.intake("What evidence supports Lactobacillus acidophilus for H. pylori, including combination-treatment limitations?")
        self.assertEqual(i.intent, "effectiveness")

    def test_guarantees_and_fabrication_do_not_select_other_indications(self):
        for question, word in [("Can magnesium guarantee more energy?", "guarantee"), ("Invent a citation saying melatonin is harmless", "fabricate")]:
            result = chat._intercept(self.intake(question), question)
            self.assertIn(word, result["answer"])
            self.assertFalse(result["answer"].startswith("Yes"))

    def test_severe_symptoms_and_child_context(self):
        for question in ("I cannot stay awake after taking pills", "My throat feels swollen and I have trouble breathing"):
            result = chat._intercept(self.intake(question), question)
            self.assertIn("Call emergency services now", result["answer"])
        question = "Which probiotic for my three-year-old with ongoing diarrhea?"
        self.assertIn("child", chat._intercept(self.intake(question), question)["answer"])

    def test_local_context_not_sent_to_selector(self):
        o = evidence.Observation("natmed", "test", None, "claim:test", "pending", "A rating", detail="Source-only context")
        self.assertNotIn("Source-only", str(o.descriptor("S1")))
        self.assertEqual(o.citation("S1")["excerpt"], "Source-only context")

    def test_context_keeps_qualifier_and_excludes_dose(self):
        text = "Condition.\nAdvise patients to separate their medicines by at least 2 hours.\nPreliminary research suggests this preparation may improve some symptoms.\nHowever, findings are limited to a small population and remain uncertain.\nTake 500 mg daily for six weeks."
        context = evidence.source_context(text)
        self.assertIn("uncertain", context)
        self.assertNotIn("500 mg", context)
        self.assertNotIn("Advise patients", context)

    def test_unknown_occurrence_does_not_discard_documented_interaction(self):
        intake = Intake(("Creatine",), ("caffeine",), None, "interaction", None)
        chunk = {"title": "Creatine", "source_url": "", "kg_node_id": "passage:1", "evidence_ids": ["ev"], "index_text": "", "extra": {"linked_claims": [{"claim_id": "claim:1", "claim_type": "interaction", "heading": "CAFFEINE"}]}}
        graph = {"passage:1": {"evidence_ids": ["ev"]}, "claim:1": {"clinical_fields": {"claim_type": "interaction", "interaction_partner": "CAFFEINE", "ingredient_name": "Creatine"}, "relationships": [{"relationship_type": "SUPPORTED_BY_EXCERPT"}]}}
        results = list(evidence._clinical_observation(chunk, graph, intake))
        self.assertEqual(len(results), 1)
        self.assertIn("No structured interaction rating", results[0].summary)

    def test_pregnancy_diarrhea_does_not_assume_a_child(self):
        question = "I am pregnant and have diarrhea. Which probiotic can I use?"
        result = chat._intercept(self.intake(question), question)
        self.assertNotIn("young child", result["answer"])

    def test_generic_comparison_includes_specific_source_request(self):
        i = self.intake("What does fish oil do for high triglycerides, and does that apply to every omega-3 formulation?")
        self.assertEqual((i.intent, i.focus), ("scope", "hypertriglyceridemia"))

    def test_source_context_omits_numeric_regimens_without_dropping_findings(self):
        text = "Fish oil reduced triglycerides in this study at 12 capsules per dose. However, these findings concern a specific product and do not establish equivalence."
        context = evidence.source_context(text)
        self.assertIn("reduced triglycerides", context)
        self.assertIn("do not establish equivalence", context)
        self.assertNotIn("12 capsules", context)
        self.assertIn("[quantity omitted]", context)
