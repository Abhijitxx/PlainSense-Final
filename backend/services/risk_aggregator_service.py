"""
Risk Aggregator Service
Collects, deduplicates, categorizes, and summarizes document-level risks
from all clauses.
"""

import logging
import re
from typing import Dict, List
from collections import Counter

logger = logging.getLogger(__name__)


class RiskAggregatorService:
    """
    Aggregates risks from all clauses into a clean document-level summary.

    Features:
    - Deduplication via Jaccard similarity (threshold 0.65)
    - Categorization into 8 risk types
    - Three-level severity assessment (HIGH / MEDIUM / LOW)
    - Plain-text output (no emojis)
    """

    def __init__(self):
        self.risk_categories: Dict[str, List[str]] = {
            'financial': [
                'payment', 'fee', 'cost', 'penalty', 'charge', 'expense',
                'compensation', 'damages', 'indemnity', 'liability', 'amount',
                'price', 'rate', 'interest', 'fine', 'deposit', 'refund',
                'invoice', 'overdue', 'late', 'default',
            ],
            'termination': [
                'termination', 'cancel', 'end', 'expire', 'renewal', 'extension',
                'notice period', 'breach', 'default', 'discontinue', 'exit',
                'withdraw', 'revoke',
            ],
            'liability': [
                'liability', 'responsible', 'indemnify', 'hold harmless',
                'negligence', 'fault', 'damage', 'loss', 'claim', 'sue',
                'legal action', 'third party claim',
            ],
            'restriction': [
                'non-compete', 'exclusive', 'restrict', 'prohibit', 'limit',
                'confidential', 'non-disclosure', 'non-solicitation', 'nda',
                'proprietary', 'trade secret',
            ],
            'rights': [
                'waiver', 'forfeit', 'surrender', 'assign', 'transfer',
                'rights', 'ownership', 'intellectual property', 'ip', 'copyright',
                'patent', 'trademark',
            ],
            'dispute': [
                'arbitration', 'jurisdiction', 'governing law', 'dispute',
                'litigation', 'court', 'settlement', 'mediation', 'venue',
                'forum', 'adjudication',
            ],
            'modification': [
                'amend', 'modify', 'change', 'update', 'revise', 'alter',
                'unilateral', 'discretion', 'sole discretion', 'without consent',
            ],
            'privacy': [
                'data', 'privacy', 'personal information', 'consent',
                'share', 'third party', 'collect', 'process', 'store',
                'gdpr', 'pdpa',
            ],
        }

        # HIGH severity: clauses that could cause major financial/legal harm
        self.high_severity_keywords: List[str] = [
            'indemnify', 'indemnification', 'unlimited liability',
            'personal guarantee', 'waive', 'waiver of rights',
            'non-refundable', 'automatic renewal', 'sole discretion',
            'without notice', 'binding arbitration', 'class action waiver',
            'liquidated damages', 'penalty', 'forfeit', 'compound',
            'compounded', 'irrevocable', 'perpetual',
        ]

        # MEDIUM severity: significant but manageable risks
        self.medium_severity_keywords: List[str] = [
            'liability limit', 'termination fee', 'notice required',
            'confidentiality', 'non-compete', 'jurisdiction',
            'governing law', 'modification', 'assignment', 'interest',
            'late payment', 'renewal', 'exclusivity', 'restriction',
        ]

        logger.info("Risk Aggregator Service initialized")

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def aggregate_risks(self, all_risks: List[str]) -> List[str]:
        """
        Aggregate risks from all clauses into a document-level summary.

        Args:
            all_risks: Raw risk strings from all clause simplifications.

        Returns:
            Deduplicated, categorized, severity-sorted risk summary.
        """
        if not all_risks:
            return ["No significant risks identified in this document."]

        normalized = [self._normalize_risk(r) for r in all_risks if r and r.strip()]
        unique = self._deduplicate(normalized)
        categorized = self._categorize(unique)
        summary = self._build_summary(categorized)

        logger.info(f"Aggregated {len(all_risks)} risks into {len(summary)} summary items")
        return summary

    # ------------------------------------------------------------------ #
    #  Normalization & deduplication                                       #
    # ------------------------------------------------------------------ #

    def _normalize_risk(self, risk: str) -> str:
        risk = ' '.join(risk.split())
        prefixes = ['risk:', 'warning:', 'caution:', 'note:', 'concern:',
                    'high:', 'medium:', 'low:']
        lower = risk.lower()
        for p in prefixes:
            if lower.startswith(p):
                risk = risk[len(p):].strip()
                break
        return risk

    def _deduplicate(self, risks: List[str]) -> List[str]:
        """Remove risks that are >= 65% similar to an already-seen risk."""
        unique: List[str] = []
        seen_word_sets: List[set] = []

        for risk in risks:
            words = set(re.sub(r'[^\w\s]', '', risk.lower()).split())
            duplicate = False
            for seen in seen_word_sets:
                inter = len(words & seen)
                union = len(words | seen)
                if union > 0 and inter / union >= 0.65:
                    duplicate = True
                    break
            if not duplicate:
                unique.append(risk)
                seen_word_sets.append(words)

        return unique

    # ------------------------------------------------------------------ #
    #  Categorization & severity                                           #
    # ------------------------------------------------------------------ #

    def _categorize(self, risks: List[str]) -> Dict[str, List[Dict]]:
        categorized: Dict[str, List[Dict]] = {c: [] for c in self.risk_categories}
        categorized['other'] = []

        for risk in risks:
            lower = risk.lower()
            best_cat = 'other'
            best_count = 0
            for cat, keywords in self.risk_categories.items():
                count = sum(1 for kw in keywords if kw in lower)
                if count > best_count:
                    best_count = count
                    best_cat = cat
            severity = self._severity(lower)
            categorized[best_cat].append({'text': risk, 'severity': severity})

        return categorized

    def _severity(self, risk_lower: str) -> str:
        for kw in self.high_severity_keywords:
            if kw in risk_lower:
                return 'high'
        for kw in self.medium_severity_keywords:
            if kw in risk_lower:
                return 'medium'
        return 'low'

    # ------------------------------------------------------------------ #
    #  Summary generation                                                  #
    # ------------------------------------------------------------------ #

    def _build_summary(self, categorized: Dict[str, List[Dict]]) -> List[str]:
        summary: List[str] = []

        high_risks = [
            r for cat_risks in categorized.values()
            for r in cat_risks if r['severity'] == 'high'
        ]
        medium_risks = [
            r for cat_risks in categorized.values()
            for r in cat_risks if r['severity'] == 'medium'
        ]
        total = sum(len(v) for v in categorized.values())

        # Overall alert line
        if high_risks:
            summary.append(
                f"HIGH RISK — {len(high_risks)} high-severity issue(s) found. "
                "Review carefully before signing."
            )
        if medium_risks:
            summary.append(
                f"CAUTION — {len(medium_risks)} medium-severity issue(s) identified."
            )

        # Category labels (no emojis)
        category_labels = {
            'financial':    'Financial Risk',
            'termination':  'Termination Risk',
            'liability':    'Liability Risk',
            'restriction':  'Restriction',
            'rights':       'Rights & IP',
            'dispute':      'Dispute Resolution',
            'modification': 'Modification Risk',
            'privacy':      'Privacy & Data',
            'other':        'Other Concern',
        }

        for category, risks in categorized.items():
            if not risks:
                continue
            label = category_labels.get(category, category.title())

            # Sort: high first, then medium, then low
            ordered = sorted(
                risks,
                key=lambda r: {'high': 0, 'medium': 1, 'low': 2}[r['severity']],
            )

            for risk in ordered[:4]:   # cap per category to avoid flooding
                sev_tag = f"[{risk['severity'].upper()}]"
                summary.append(f"{label} {sev_tag}: {risk['text']}")

        # Footer
        if total == 0:
            summary.append(
                "No significant risks identified. We still recommend reviewing "
                "this document with a legal professional before signing."
            )
        else:
            active_cats = sum(1 for v in categorized.values() if v)
            summary.append(
                f"Total: {total} risk item(s) across {active_cats} category/categories. "
                "Consult a legal professional for advice specific to your situation."
            )

        return summary

    # ------------------------------------------------------------------ #
    #  Statistics                                                          #
    # ------------------------------------------------------------------ #

    def get_risk_statistics(self, all_risks: List[str]) -> Dict:
        normalized = [self._normalize_risk(r) for r in all_risks if r]
        unique = self._deduplicate(normalized)
        categorized = self._categorize(unique)

        stats: Dict = {
            'total_raw': len(all_risks),
            'total_unique': len(unique),
            'by_category': {},
            'by_severity': {'high': 0, 'medium': 0, 'low': 0},
        }

        for cat, risks in categorized.items():
            if risks:
                stats['by_category'][cat] = len(risks)
                for r in risks:
                    stats['by_severity'][r['severity']] += 1

        return stats
