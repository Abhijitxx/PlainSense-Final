"""
Entity Validator Service
Validates that critical entities (money, percentages, dates, obligation numbers,
party names) are preserved during simplification.

Only checks what actually MATTERS for legal accuracy:
  - Money amounts (Rs 12,00,000 must still be there)
  - Percentages (18% must still be there)
  - Dates (15 March 2024 must still be there)
  - Obligation numbers (12 months, 15 days must still be there)
  - Multi-word party names (AlphaTech Solutions Private Limited must still be there)

Does NOT check:
  - Generic legal references ("this agreement", "companies act")
  - Years embedded in legislation names (Companies Act, 2013)
  - Postal/PIN codes or street numbers in addresses
"""

import logging
import re
from typing import Dict, List, Set

logger = logging.getLogger(__name__)

# Generic legal phrases that must NOT be treated as named entities requiring
# verbatim preservation — Gemini is allowed to simplify these.
_GENERIC_LEGAL_TERMS: Set[str] = {
    'this agreement', 'this contract', 'this service agreement',
    'the agreement', 'the contract', 'the parties', 'the party',
    'companies act', 'indian contract act', 'arbitration and conciliation act',
    'information technology act', 'sale of goods act',
    'governing law', 'jurisdiction', 'force majeure', 'hereinafter',
    'hereinafter referred', 'herein', 'schedule', 'annexure', 'exhibit',
    'appendix', 'whereas', 'now therefore', 'in witness whereof',
}


class EntityValidatorService:
    """
    Validates entity preservation between original and simplified legal text.
    Uses focused regex patterns — only flags things that materially change meaning.
    """

    def __init__(self):
        logger.info("Entity Validator Service initialized (focused regex)")

        # Money: Rs/INR/$ amounts and written rupee amounts
        self.money_pattern = re.compile(
            r'(?:Rs\.?|₹|\$|USD|INR|EUR|GBP|£)\s*[\d,]+(?:\.\d{1,2})?'
            r'|[\d,]+(?:\.\d{1,2})?\s*(?:rupees?|dollars?|euros?|lakhs?\s*(?:only)?|crores?\s*(?:only)?)',
            re.IGNORECASE,
        )

        # Percentages
        self.percentage_pattern = re.compile(
            r'\d+(?:\.\d+)?\s*(?:%|percent\b|per\s*cent\b)',
            re.IGNORECASE,
        )

        # Dates: "15 March 2024", "1 April 2024", "15/03/2024"
        self.date_pattern = re.compile(
            r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}'
            r'|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*'
            r'\s*,?\s*\d{2,4}'
            r'|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*'
            r'\s+\d{1,2}\s*,?\s*\d{2,4}',
            re.IGNORECASE,
        )

        # Obligation numbers: digits followed by time/count units
        # Captures the numeric part only — e.g. "twelve (12) months" -> "12"
        self.obligation_number_pattern = re.compile(
            r'(?:\b\w+\s+)?\((\d{1,4})\)\s*'
            r'(?:months?|days?|years?|weeks?|hours?|installments?|tranches?|'
            r'copies?|times?|payments?|quarters?)\b'
            r'|\b(\d{1,4})\s*'
            r'(?:months?|days?|years?|weeks?|hours?|installments?|tranches?|'
            r'copies?|times?|payments?|quarters?)\b',
            re.IGNORECASE,
        )

        # Proper noun phrases: 3+ consecutive title-case words (catches org names)
        self.proper_noun_pattern = re.compile(
            r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+){2,}\b'
            r'|\b[A-Z][a-z]+(?:\s+(?:Private|Public|Limited|Pvt|Ltd|LLP|LLC|Inc|Corp)\.?)+\b',
        )

        # Written numbers mapping for obligation number checking
        self._written_numbers = {
            'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
            'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
            'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14,
            'fifteen': 15, 'sixteen': 16, 'seventeen': 17, 'eighteen': 18,
            'nineteen': 19, 'twenty': 20, 'thirty': 30, 'sixty': 60,
            'ninety': 90,
        }

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def validate_entities(self, original: str, simplified: str) -> bool:
        """
        Returns True if critical entities are adequately preserved (>= 80%).
        """
        if not original or not simplified:
            return False

        orig = self._extract_critical(original)
        simp = self._extract_critical(simplified)

        missing: List[str] = []

        # --- Money ---
        for amt in orig['money']:
            num = self._to_float(self._extract_digits(amt))
            if num is not None and not self._number_in_text(num, simplified):
                missing.append(f"Money: {amt}")

        # --- Percentages ---
        for pct in orig['percentages']:
            num = self._to_float(self._extract_digits(pct))
            if num is not None and not self._number_in_text(num, simplified):
                missing.append(f"Percentage: {pct}")

        # --- Dates ---
        for date in orig['dates']:
            if not self._date_present(date, simplified):
                missing.append(f"Date: {date}")

        # --- Obligation numbers (months, days, etc.) ---
        for num_str in orig['obligation_numbers']:
            num = self._to_float(num_str)
            if num is not None and not self._number_in_text(num, simplified):
                missing.append(f"Obligation number: {num_str}")

        # --- Party names (multi-word org names) ---
        for name in orig['party_names']:
            if not self._name_present(name, simplified):
                missing.append(f"Party name: {name}")

        # Calculate preservation rate
        total = (
            len(orig['money']) + len(orig['percentages'])
            + len(orig['dates']) + len(orig['obligation_numbers'])
            + len(orig['party_names'])
        )

        if total == 0:
            return True

        preservation_rate = 1.0 - (len(missing) / max(total, 1))

        if missing:
            logger.warning(f"Missing entities: {missing}")
        logger.info(f"Entity preservation rate: {preservation_rate:.2%}")

        return preservation_rate >= 0.8

    # ------------------------------------------------------------------ #
    #  Extraction                                                          #
    # ------------------------------------------------------------------ #

    def _extract_critical(self, text: str) -> Dict[str, Set[str]]:
        result: Dict[str, Set[str]] = {
            'money': set(),
            'percentages': set(),
            'dates': set(),
            'obligation_numbers': set(),
            'party_names': set(),
        }

        for m in self.money_pattern.finditer(text):
            result['money'].add(m.group().strip())

        for m in self.percentage_pattern.finditer(text):
            result['percentages'].add(m.group().strip())

        for m in self.date_pattern.finditer(text):
            result['dates'].add(m.group().lower().strip())

        for m in self.obligation_number_pattern.finditer(text):
            # Group 1 = parenthesised form "(12) months", group 2 = plain "12 months"
            num = m.group(1) or m.group(2)
            if num:
                result['obligation_numbers'].add(num)

        for m in self.proper_noun_pattern.finditer(text):
            phrase = m.group().strip()
            normalized = phrase.lower()
            if normalized not in _GENERIC_LEGAL_TERMS and len(phrase.split()) >= 2:
                result['party_names'].add(phrase)

        return result

    # ------------------------------------------------------------------ #
    #  Checking helpers                                                    #
    # ------------------------------------------------------------------ #

    def _extract_digits(self, text: str) -> str:
        """Pull the first run of digits/commas/dots from a string."""
        m = re.search(r'[\d,]+(?:\.\d+)?', text)
        return m.group() if m else ''

    def _to_float(self, s: str):
        """Convert digit string to float, return None on failure."""
        try:
            return float(s.replace(',', ''))
        except (ValueError, AttributeError):
            return None

    def _number_in_text(self, num: float, text: str) -> bool:
        """Check if a numeric value appears anywhere in text (any format)."""
        # Check digit representations
        for m in re.finditer(r'[\d,]+(?:\.\d+)?', text):
            try:
                if abs(float(m.group().replace(',', '')) - num) < 0.01:
                    return True
            except ValueError:
                pass

        # Check written-out forms for small integers
        if num == int(num):
            for word, val in self._written_numbers.items():
                if val == int(num) and re.search(r'\b' + word + r'\b', text, re.I):
                    return True

        return False

    def _date_present(self, date: str, text: str) -> bool:
        """Check if a date appears in text, tolerating minor format variations."""
        if date.lower() in text.lower():
            return True

        # Try matching year + month together
        year_m = re.search(r'\b(20\d{2}|19\d{2})\b', date)
        month_m = re.search(
            r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)', date, re.I
        )

        if year_m and month_m:
            year = year_m.group()
            month = month_m.group()[:3].title()
            if year in text and re.search(month, text, re.I):
                return True

        return False

    def _name_present(self, name: str, text: str) -> bool:
        """Check if a party name appears in simplified text."""
        if name.lower() in text.lower():
            return True

        # Check if key content words (excluding company suffixes) appear
        stop = {
            'the', 'of', 'and', 'or', 'a', 'an', 'in', 'on', 'at', 'to',
            'for', 'pvt', 'ltd', 'llp', 'inc', 'corp', 'private', 'limited',
            'public', 'solutions', 'services', 'enterprises', 'technologies',
        }
        words = [w.lower() for w in name.split() if w.lower() not in stop]
        if not words:
            return True

        found = sum(1 for w in words if re.search(r'\b' + re.escape(w) + r'\b', text, re.I))
        return found / len(words) >= 0.6

    def get_detailed_comparison(self, original: str, simplified: str) -> Dict:
        """Return a detailed breakdown for debugging."""
        orig = self._extract_critical(original)
        simp = self._extract_critical(simplified)
        return {
            'original': {k: list(v) for k, v in orig.items()},
            'simplified': {k: list(v) for k, v in simp.items()},
        }
