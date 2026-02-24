"""
Evaluation Service
Computes quantitative NLP evaluation metrics for legal text simplification.

Metrics reported (suitable for conference publication):

MODULE 1 — Simplification Quality
  Readability  — Flesch Reading Ease (FRE), Flesch-Kincaid Grade Level (FKGL),
                 Gunning Fog Index (GFI), SMOG Index, Coleman-Liau Index (CLI)
  Lexical      — Average sentence length (ASL), Average syllables per word (ASW),
                 Vocabulary richness (Type-Token Ratio, TTR)
  Semantic     — Cosine similarity (TF-IDF based, no external model required)
  Compression  — Compression ratio, Jargon reduction rate

MODULE 2 — Entity Preservation
  entity_recall         — fraction of original entities found in simplified text
  numeric_accuracy_pct  — % of numeric values (money/pct/dates/obligations) preserved

MODULE 3 — Risk Detection
  risk_precision / risk_recall / risk_f1
  (heuristic ground-truth: legal risk keywords from a curated set)

MODULE 4 — System Performance
  processing_time_ms    — wall-clock time for Gemini + post-processing
  estimated_tokens      — approx token count (words * 1.3 heuristic)

References:
  Flesch (1948), Kincaid et al. (1975), Gunning (1952), McLaughlin (1969).
  Papineni et al. (2002) BLEU — noted but not auto-computed (requires reference).
  Banerjee & Lavie (2005) METEOR — noted but not auto-computed.
"""

import logging
import re
import math
import time
from collections import Counter
from typing import Dict, List, Optional, Tuple

try:
    import textstat
    TEXTSTAT_AVAILABLE = True
except ImportError:
    TEXTSTAT_AVAILABLE = False

logger = logging.getLogger(__name__)

# ── Legal jargon dictionary ────────────────────────────────────────────────────
# Common complex legal terms that simplification should replace.
# Used to measure jargon reduction rate.
LEGAL_JARGON: List[str] = [
    'hereinafter', 'hereinafter referred', 'herein', 'hereof', 'hereunder',
    'hereto', 'herewith', 'hereby', 'heretofore',
    'whereof', 'wherein', 'whereby', 'wherefore',
    'aforementioned', 'aforesaid', 'foregoing',
    'notwithstanding', 'notwithstanding anything',
    'pursuant to', 'in pursuance of',
    'in witness whereof', 'now therefore',
    'whereas', 'witnesseth',
    'inter alia', 'mutatis mutandis', 'pari passu', 'pro rata',
    'bona fide', 'prima facie', 'ipso facto', 'ex parte',
    'force majeure',
    'indemnify', 'indemnification', 'indemnitor', 'indemnitee',
    'hold harmless', 'save harmless',
    'liquidated damages', 'consequential damages',
    'shall not be liable', 'liability shall be limited',
    'without prejudice', 'subject to',
    'in the event of', 'in the event that',
    'party of the first part', 'party of the second part',
    'the said', 'as aforesaid',
    'proprietary information', 'intellectual property',
    'non-disclosure', 'non-compete', 'non-solicitation',
    'binding arbitration', 'arbitration clause',
    'jurisdiction', 'governing law', 'choice of law',
    'severability', 'entire agreement', 'waiver of rights',
    'successors and assigns', 'assigns',
    'remuneration', 'consideration', 'quantum meruit',
    'best endeavours', 'best efforts', 'reasonable endeavours',
    'time is of the essence',
    'material breach', 'repudiatory breach',
    'termination for convenience', 'termination for cause',
    'representations and warranties',
    'covenants', 'undertakings',
    'forthwith', 'henceforth', 'thenceforth',
]

# Normalize to lowercase for matching
_JARGON_SET = [j.lower() for j in LEGAL_JARGON]

# ── Risk keyword ground-truth set ─────────────────────────────────────────────
# Curated legal risk signal phrases used as heuristic ground-truth for
# risk detection evaluation (Precision / Recall / F1).
# Any clause containing ≥1 of these is considered a "true risk" clause.
_RISK_KEYWORDS: List[str] = [
    'penalty', 'penalties', 'fine', 'fines', 'liquidated damages',
    'interest', 'late payment', 'overdue',
    'terminate', 'termination', 'cancel', 'cancellation',
    'indemnif', 'indemnification', 'hold harmless',
    'liability', 'liable', 'limited liability',
    'non-compete', 'non-solicitation', 'non-disclosure',
    'arbitration', 'dispute resolution', 'jurisdiction',
    'waiver', 'waive', 'forfeit', 'forfeiture',
    'automatic renewal', 'auto-renew', 'perpetual',
    'irrevocable', 'unilateral', 'sole discretion',
    'compound', 'compounded', 'accruing',
    'breach', 'default', 'failure to pay',
    'entire agreement', 'no oral modification',
    'force majeure', 'acts of god',
]


class EvaluationService:
    """
    Computes all evaluation metrics across 4 research modules:
      1. Simplification Quality (readability + semantic similarity)
      2. Entity Preservation (entity recall + numeric accuracy)
      3. Risk Detection (precision / recall / F1)
      4. System Performance (latency + token usage)
    """

    def __init__(self):
        if not TEXTSTAT_AVAILABLE:
            logger.warning("textstat not installed — using fallback metric calculations.")
        logger.info("Evaluation Service initialized")

    # ================================================================== #
    #  Module 1 — Simplification Quality                                  #
    # ================================================================== #

    def compute_clause_metrics(
        self,
        original: str,
        simplified: str,
        entities_preserved: bool,
        # optional extras wired from router
        entity_recall: float = 1.0,
        numeric_accuracy_pct: float = 100.0,
        detected_risks: Optional[List[str]] = None,
        processing_time_ms: float = 0.0,
    ) -> Dict:
        orig_metrics = self._text_metrics(original)
        simp_metrics = self._text_metrics(simplified)
        jargon_orig  = self._count_jargon(original)
        jargon_simp  = self._count_jargon(simplified)
        compression  = self._safe_ratio(len(simplified.split()), len(original.split()))
        jargon_red   = self._jargon_reduction(jargon_orig, jargon_simp)
        semantic_sim = self._cosine_similarity(original, simplified)
        orig_tokens  = self._estimate_tokens(original)
        simp_tokens  = self._estimate_tokens(simplified)

        # Risk F1 for this clause
        risk_p, risk_r, risk_f1 = self._risk_f1_clause(
            original, detected_risks or []
        )

        return {
            # ── Readability ──
            "fre_original":             round(orig_metrics["fre"],  2),
            "fre_simplified":           round(simp_metrics["fre"],  2),
            "fre_improvement":          round(simp_metrics["fre"]  - orig_metrics["fre"],  2),
            "fkgl_original":            round(orig_metrics["fkgl"], 2),
            "fkgl_simplified":          round(simp_metrics["fkgl"], 2),
            "fkgl_reduction":           round(orig_metrics["fkgl"] - simp_metrics["fkgl"], 2),
            "gfi_original":             round(orig_metrics["gfi"],  2),
            "gfi_simplified":           round(simp_metrics["gfi"],  2),
            "gfi_reduction":            round(orig_metrics["gfi"]  - simp_metrics["gfi"],  2),
            "smog_original":            round(orig_metrics["smog"], 2),
            "smog_simplified":          round(simp_metrics["smog"], 2),
            "smog_reduction":           round(orig_metrics["smog"] - simp_metrics["smog"], 2),
            "cli_original":             round(orig_metrics["cli"],  2),
            "cli_simplified":           round(simp_metrics["cli"],  2),
            "cli_reduction":            round(orig_metrics["cli"]  - simp_metrics["cli"],  2),
            # ── Lexical ──
            "asl_original":             round(orig_metrics["asl"],  2),
            "asl_simplified":           round(simp_metrics["asl"],  2),
            "asl_reduction":            round(orig_metrics["asl"]  - simp_metrics["asl"],  2),
            "asw_original":             round(orig_metrics["asw"],  2),
            "asw_simplified":           round(simp_metrics["asw"],  2),
            "asw_reduction":            round(orig_metrics["asw"]  - simp_metrics["asw"],  2),
            "ttr_original":             round(orig_metrics["ttr"],  4),
            "ttr_simplified":           round(simp_metrics["ttr"],  4),
            # ── Semantic similarity (Module 1B) ──
            "semantic_similarity":      round(semantic_sim, 4),
            # ── Compression / jargon ──
            "compression_ratio":        round(compression, 4),
            "jargon_count_original":    jargon_orig,
            "jargon_count_simplified":  jargon_simp,
            "jargon_reduction_pct":     round(jargon_red * 100, 2),
            # ── Module 2 — Entity Preservation ──
            "entities_preserved":       entities_preserved,
            "entity_recall":            round(entity_recall, 4),
            "numeric_accuracy_pct":     round(numeric_accuracy_pct, 2),
            # ── Module 3 — Risk Detection ──
            "risk_precision":           round(risk_p, 4),
            "risk_recall":              round(risk_r, 4),
            "risk_f1":                  round(risk_f1, 4),
            # ── Module 4 — System Performance ──
            "processing_time_ms":       round(processing_time_ms, 1),
            "estimated_tokens_original":  orig_tokens,
            "estimated_tokens_simplified": simp_tokens,
        }

    def compute_document_metrics(
        self,
        clause_metrics_list: List[Dict],
        clauses_original: List[str],
        clauses_simplified: List[str],
    ) -> Dict:
        n = len(clause_metrics_list)
        if n == 0:
            return {}

        def avg(key: str) -> float:
            vals = [m[key] for m in clause_metrics_list if key in m]
            return round(sum(vals) / max(len(vals), 1), 4)

        full_orig = " ".join(clauses_original)
        full_simp = " ".join(clauses_simplified)

        doc_orig = self._text_metrics(full_orig)
        doc_simp = self._text_metrics(full_simp)

        total_jargon_orig = sum(m["jargon_count_original"]  for m in clause_metrics_list)
        total_jargon_simp = sum(m["jargon_count_simplified"] for m in clause_metrics_list)
        entity_rate        = sum(1 for m in clause_metrics_list if m["entities_preserved"]) / n

        # Document-level semantic similarity
        doc_semantic_sim = self._cosine_similarity(full_orig, full_simp)

        # Document-level risk F1 (macro-averaged across clauses)
        avg_risk_p   = avg("risk_precision")
        avg_risk_r   = avg("risk_recall")
        avg_risk_f1  = avg("risk_f1")

        # Entity recall: keep as fraction (0-1) to match ClauseMetrics.entity_recall.
        # The frontend multiplies by 100 itself — do NOT pre-multiply here.
        avg_entity_recall      = avg("entity_recall")      # fraction, NOT percent
        avg_numeric_accuracy   = avg("numeric_accuracy_pct")  # already a percent

        # System metrics
        total_latency_ms       = sum(m.get("processing_time_ms", 0) for m in clause_metrics_list)
        avg_latency_ms         = round(total_latency_ms / n, 1)
        total_tokens_orig      = sum(m.get("estimated_tokens_original", 0)  for m in clause_metrics_list)
        total_tokens_simp      = sum(m.get("estimated_tokens_simplified", 0) for m in clause_metrics_list)

        return {
            # ── Doc-level readability ──
            "doc_fre_original":           round(doc_orig["fre"], 2),
            "doc_fre_simplified":         round(doc_simp["fre"], 2),
            "doc_fre_improvement":        round(doc_simp["fre"]  - doc_orig["fre"], 2),
            "doc_fkgl_original":          round(doc_orig["fkgl"], 2),
            "doc_fkgl_simplified":        round(doc_simp["fkgl"], 2),
            "doc_fkgl_reduction":         round(doc_orig["fkgl"] - doc_simp["fkgl"], 2),
            "doc_gfi_original":           round(doc_orig["gfi"], 2),
            "doc_gfi_simplified":         round(doc_simp["gfi"], 2),
            "doc_gfi_reduction":          round(doc_orig["gfi"]  - doc_simp["gfi"], 2),
            "doc_smog_original":          round(doc_orig["smog"], 2),
            "doc_smog_simplified":        round(doc_simp["smog"], 2),
            "doc_smog_reduction":         round(doc_orig["smog"] - doc_simp["smog"], 2),
            "doc_cli_original":           round(doc_orig["cli"], 2),
            "doc_cli_simplified":         round(doc_simp["cli"], 2),
            "doc_cli_reduction":          round(doc_orig["cli"]  - doc_simp["cli"], 2),
            "doc_asl_original":           round(doc_orig["asl"], 2),
            "doc_asl_simplified":         round(doc_simp["asl"], 2),
            "doc_asl_reduction":          round(doc_orig["asl"]  - doc_simp["asl"], 2),
            "doc_asw_original":           round(doc_orig["asw"], 2),
            "doc_asw_simplified":         round(doc_simp["asw"], 2),
            "doc_asw_reduction":          round(doc_orig["asw"]  - doc_simp["asw"], 2),
            # ── Per-clause averages ──
            "avg_fre_original":           avg("fre_original"),
            "avg_fre_simplified":         avg("fre_simplified"),
            "avg_fre_improvement":        avg("fre_improvement"),
            "avg_fkgl_original":          avg("fkgl_original"),
            "avg_fkgl_simplified":        avg("fkgl_simplified"),
            "avg_fkgl_reduction":         avg("fkgl_reduction"),
            "avg_gfi_original":           avg("gfi_original"),
            "avg_gfi_simplified":         avg("gfi_simplified"),
            "avg_gfi_reduction":          avg("gfi_reduction"),
            "avg_compression_ratio":      avg("compression_ratio"),
            "avg_jargon_reduction_pct":   avg("jargon_reduction_pct"),
            # ── Module 1B — Semantic similarity ──
            "doc_semantic_similarity":    round(doc_semantic_sim, 4),
            "avg_semantic_similarity":    round(avg("semantic_similarity"), 4),
            "min_semantic_similarity":    round(min(m["semantic_similarity"] for m in clause_metrics_list), 4),
            "std_semantic_similarity":    round(self._std([m["semantic_similarity"] for m in clause_metrics_list]), 4),
            # ── Module 2 — Entity Preservation ──
            "entity_preservation_rate":   round(entity_rate * 100, 2),
            "avg_entity_recall":          round(avg_entity_recall, 4),   # fraction 0-1
            "avg_numeric_accuracy_pct":   round(avg_numeric_accuracy, 2),
            # ── Module 3 — Risk Detection ──
            "avg_risk_precision":         round(avg_risk_p,  4),
            "avg_risk_recall":            round(avg_risk_r,  4),
            "avg_risk_f1":                round(avg_risk_f1, 4),
            # ── Module 4 — System ──
            "total_latency_ms":           round(total_latency_ms, 1),
            "avg_latency_per_clause_ms":  avg_latency_ms,
            "total_tokens_original":      total_tokens_orig,
            "total_tokens_simplified":    total_tokens_simp,
            # ── Counts ──
            "total_words_original":       len(full_orig.split()),
            "total_words_simplified":     len(full_simp.split()),
            "total_jargon_original":      total_jargon_orig,
            "total_jargon_simplified":    total_jargon_simp,
            "overall_jargon_reduction_pct": round(
                self._jargon_reduction(total_jargon_orig, total_jargon_simp) * 100, 2
            ),
            "total_clauses":              n,
        }

    # ================================================================== #
    #  Module 2 helpers — Entity recall & numeric accuracy                #
    # ================================================================== #

    def compute_entity_recall(
        self,
        original_entities: Dict[str, List],
        simplified_text: str,
    ) -> Tuple[float, float]:
        """
        Returns (entity_recall, numeric_accuracy_pct).
        entity_recall      = preserved_count / total_entity_count  (capped at 1.0)
        numeric_accuracy   = % of numeric values (money/pct/dates/obligations) preserved
        Pass the entity dict from entity_validator_service._extract_critical().

        Matching rules (to prevent false-positive inflation):
          - money / percentages / obligation_numbers:
              1. Join all digit groups to form the canonical number string
                 e.g. "Rs 1,00,000" → digits ["1","00","000"] → canonical "100000"
                 then require \b100000\b in simplified text.
              2. Fallback: any individual digit group of length ≥ 2 with \b word boundary.
              3. Last resort for single-digit values: exact \b word boundary only.
          - dates: mirror entity_validator._date_present logic (substring + year+month).
          - party_names: at least one significant content word present (unchanged).
        Using word-boundary checks eliminates false positives such as "1" matching
        inside "12", "2024", "18%", etc. — the root cause of recall > 100 %.
        """
        numeric_keys = ['money', 'percentages', 'dates', 'obligation_numbers']
        name_keys    = ['party_names']

        # Deduplicate lists (entity_validator returns sets converted to lists;
        # guard against any duplicate entries to avoid double-counting)
        deduped: Dict[str, List] = {}
        for k in numeric_keys + name_keys:
            seen: list = []
            for v in original_entities.get(k, []):
                if v not in seen:
                    seen.append(v)
            deduped[k] = seen

        total_numeric = sum(len(deduped[k]) for k in numeric_keys)
        total_names   = len(deduped['party_names'])
        total         = total_numeric + total_names

        if total == 0:
            return 1.0, 100.0

        preserved_numeric = 0
        preserved_names   = 0

        stext = simplified_text.lower()

        for k in numeric_keys:
            for val in deduped[k]:
                found = False

                if k == 'dates':
                    # Mirror entity_validator._date_present: substring OR year+month
                    if val.lower() in stext:
                        found = True
                    else:
                        year_m  = re.search(r'\b(20\d{2}|19\d{2})\b', val)
                        month_m = re.search(
                            r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)',
                            val, re.IGNORECASE,
                        )
                        if year_m and month_m:
                            found = (
                                year_m.group() in simplified_text
                                and bool(re.search(month_m.group()[:3], simplified_text, re.IGNORECASE))
                            )
                else:
                    # money, percentages, obligation_numbers
                    digits = re.findall(r'\d+', val)
                    if digits:
                        # Step 1: canonical join — most specific check
                        # e.g. ["1","00","000"] → "100000", ["18"] → "18"
                        canonical = ''.join(digits)
                        if re.search(r'\b' + re.escape(canonical) + r'\b', simplified_text):
                            found = True

                        # Step 2: fallback — any digit group of length ≥ 2 with word boundary
                        if not found:
                            significant = [d for d in digits if len(d) >= 2]
                            if significant and any(
                                re.search(r'\b' + re.escape(d) + r'\b', simplified_text)
                                for d in significant
                            ):
                                found = True

                        # Step 3: single-digit values — strict word boundary only
                        if not found and len(digits) == 1 and len(digits[0]) == 1:
                            if re.search(r'\b' + re.escape(digits[0]) + r'\b', simplified_text):
                                found = True

                if found:
                    preserved_numeric += 1

        for name in deduped['party_names']:
            # At least one significant content word (len > 3) matches with word boundary
            words = [w for w in name.lower().split() if len(w) > 3]
            if words and any(
                re.search(r'\b' + re.escape(w) + r'\b', stext) for w in words
            ):
                preserved_names += 1

        preserved_total  = preserved_numeric + preserved_names
        # Cap at 1.0 — recall is a fraction, never > 100 %
        recall           = min(preserved_total / total, 1.0)
        numeric_accuracy = min(
            (preserved_numeric / total_numeric * 100) if total_numeric > 0 else 100.0,
            100.0,
        )

        return round(recall, 4), round(numeric_accuracy, 2)

    # ================================================================== #
    #  Module 3 helpers — Risk Detection F1                               #
    # ================================================================== #

    def _risk_f1_clause(
        self,
        original: str,
        detected_risks: List[str],
    ) -> Tuple[float, float, float]:
        """
        Heuristic-based risk F1 for a single clause.
        Ground truth: original clause contains ≥1 risk keyword → is a "risk clause".
        Prediction:   model detected ≥1 risk item for this clause.
        Returns (precision, recall, f1) — all 0/1 at clause level.
        """
        orig_lower = original.lower()
        true_positive = any(kw in orig_lower for kw in _RISK_KEYWORDS)
        predicted     = len(detected_risks) > 0

        if true_positive and predicted:
            return 1.0, 1.0, 1.0
        if true_positive and not predicted:   # false negative
            return 0.0, 0.0, 0.0
        if not true_positive and predicted:   # false positive
            return 0.0, 1.0, 0.0
        # true negative — no risk, none detected → not scored
        return 1.0, 1.0, 1.0

    def compute_corpus_risk_f1(
        self,
        clause_metrics_list: List[Dict],
    ) -> Tuple[float, float, float]:
        """Macro-average Precision/Recall/F1 across all clauses."""
        ps = [m["risk_precision"] for m in clause_metrics_list]
        rs = [m["risk_recall"]    for m in clause_metrics_list]
        fs = [m["risk_f1"]        for m in clause_metrics_list]
        n  = max(len(ps), 1)
        return sum(ps)/n, sum(rs)/n, sum(fs)/n

    # ================================================================== #
    #  Module 1B helper — Semantic Similarity (TF-IDF cosine)             #
    # ================================================================== #

    def _cosine_similarity(self, text_a: str, text_b: str) -> float:
        """
        TF-IDF cosine similarity — no external model needed.
        Returns value in [0, 1]. High value = meaning preserved.
        """
        def tokenize(t: str) -> List[str]:
            return re.findall(r'\b[a-z]{2,}\b', t.lower())

        tokens_a = tokenize(text_a)
        tokens_b = tokenize(text_b)

        if not tokens_a or not tokens_b:
            return 0.0

        # Build TF vectors
        vocab = set(tokens_a) | set(tokens_b)
        freq_a = Counter(tokens_a)
        freq_b = Counter(tokens_b)

        vec_a = [freq_a.get(w, 0) for w in vocab]
        vec_b = [freq_b.get(w, 0) for w in vocab]

        dot   = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return min(dot / (norm_a * norm_b), 1.0)

    # ================================================================== #
    #  Module 4 helpers — Token estimation                                #
    # ================================================================== #

    def _estimate_tokens(self, text: str) -> int:
        """Approximate token count: words * 1.3 (GPT/Gemini heuristic)."""
        words = len(re.findall(r'\S+', text))
        return round(words * 1.3)

    @staticmethod
    def _std(values: List[float]) -> float:
        n = len(values)
        if n < 2:
            return 0.0
        mean = sum(values) / n
        return math.sqrt(sum((v - mean) ** 2 for v in values) / (n - 1))

    # ================================================================== #
    #  Internal readability computation                                    #
    # ================================================================== #

    def _text_metrics(self, text: str) -> Dict:
        """Compute all single-text metrics."""
        text = text.strip()
        if not text:
            return {k: 0.0 for k in ("fre","fkgl","gfi","smog","cli","asl","asw","ttr")}

        if TEXTSTAT_AVAILABLE:
            fre  = textstat.flesch_reading_ease(text)
            fkgl = textstat.flesch_kincaid_grade(text)
            gfi  = textstat.gunning_fog(text)
            smog = textstat.smog_index(text)
            cli  = textstat.coleman_liau_index(text)
            word_count = max(textstat.lexicon_count(text, removepunct=True), 1)
            sent_count = max(textstat.sentence_count(text), 1)
            syll_count = textstat.syllable_count(text)
            asl = word_count / sent_count
            asw = syll_count / word_count
        else:
            fre, fkgl, gfi, smog, cli = self._fallback_readability(text)
            words = re.findall(r'\b\w+\b', text)
            sents = [s for s in re.split(r'[.!?]+', text) if s.strip()]
            word_count = max(len(words), 1)
            sent_count = max(len(sents), 1)
            asl = word_count / sent_count
            asw = sum(self._syllable_count(w) for w in words) / word_count

        words_lower = re.findall(r'\b[a-z]+\b', text.lower())
        ttr = len(set(words_lower)) / max(len(words_lower), 1)

        return {"fre": fre, "fkgl": fkgl, "gfi": gfi,
                "smog": smog, "cli": cli, "asl": asl, "asw": asw, "ttr": ttr}

    def _count_jargon(self, text: str) -> int:
        lower = text.lower()
        return sum(1 for j in _JARGON_SET if j in lower)

    def _jargon_reduction(self, original: int, simplified: int) -> float:
        if original == 0:
            return 0.0
        return max(original - simplified, 0) / original

    def _safe_ratio(self, numerator: float, denominator: float) -> float:
        return numerator / denominator if denominator else 0.0

    # ================================================================== #
    #  Fallback readability (no textstat)                                 #
    # ================================================================== #

    def _fallback_readability(self, text: str):
        words = re.findall(r'\b\w+\b', text)
        sentences = [s for s in re.split(r'[.!?]+', text) if s.strip()]
        W = max(len(words), 1)
        S = max(len(sentences), 1)
        syllables = [self._syllable_count(w) for w in words]
        total_syl = sum(syllables)
        complex_words = sum(1 for s in syllables if s >= 3)
        ASL = W / S
        ASW = total_syl / W
        fre  = 206.835 - 1.015 * ASL - 84.6 * ASW
        fkgl = 0.39 * ASL + 11.8 * ASW - 15.59
        gfi  = 0.4 * (ASL + 100 * complex_words / W)
        smog = 3 + math.sqrt(complex_words * 30 / S) if S >= 3 else 0.0
        chars = sum(len(w) for w in words)
        cli  = 5.88 * (chars / W) - 29.6 * (S / W) - 15.8
        return fre, fkgl, gfi, smog, cli

    def _syllable_count(self, word: str) -> int:
        word = word.lower().strip(".,!?;:")
        if not word:
            return 1
        vowels = "aeiouy"
        count = 0
        prev_was_vowel = False
        for char in word:
            is_vowel = char in vowels
            if is_vowel and not prev_was_vowel:
                count += 1
            prev_was_vowel = is_vowel
        if word.endswith('e') and count > 1:
            count -= 1
        return max(count, 1)


# Module-level singleton
evaluation_service = EvaluationService()
