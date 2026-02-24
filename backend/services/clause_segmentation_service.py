"""
Clause Segmentation Service
Multi-strategy clause splitter with robust OCR-output handling.
"""

import logging
import re
from typing import List

logger = logging.getLogger(__name__)


class ClauseSegmentationService:
    """
    Splits legal text into individual clauses using a waterfall of strategies:

      1. Numbered sections     — "1."  "1.1"  "2."  etc.
      2. Article/Section headers — "Article 3:", "SECTION IV"
      3. Lettered sub-clauses  — "(a)" "(b)" "a)" etc. (only when >= 4 found)
      4. Obligation starters   — "The Client agrees", "Both parties shall"
                                  handles flat-paragraph contracts with no numbering
      5. Legal phrase starters — "Provided that", "Notwithstanding" ...
      6. Paragraph splitting   — blank-line separated blocks
      7. Word-count grouping   — last resort (~120 words per clause)

    Before strategies 2-7, the text is passed through _reconstruct_paragraphs()
    which re-inserts blank lines at sentence boundaries for OCR text that has
    collapsed everything to single newlines.
    """

    TARGET_WORDS_PER_CLAUSE = 120

    def __init__(self):
        logger.info("Clause Segmentation Service initialized")

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def segment_clauses(self, text: str) -> List[str]:
        if not text or not text.strip():
            return []

        text = self._preprocess(text)

        # Strategy 1: numbered sections (check before paragraph reconstruction)
        clauses = self._split_numbered(text)
        if len(clauses) >= 2:
            logger.info(f"Strategy 1 (numbered): {len(clauses)} clauses")
            return self._finalize(clauses)

        # Detect whether the text already has proper blank-line paragraph breaks.
        # If it does, paragraph splitting is the most reliable strategy and should
        # be tried BEFORE Strategies 4 & 5 (which are designed for flat OCR text
        # with no paragraph separators and would otherwise merge whole paragraphs).
        has_paragraph_breaks = bool(re.search(r"\n\s*\n", text))

        if has_paragraph_breaks:
            # Try paragraph splitting early (before OCR reconstruction + strategies 4/5)
            clauses = self._split_paragraphs(text)
            if len(clauses) >= 2:
                logger.info(f"Strategy 6-early (paragraphs, pre-OCR): {len(clauses)} clauses")
                return self._finalize(clauses)

        # Reconstruct paragraphs for OCR/flat text before remaining strategies
        text = self._reconstruct_paragraphs(text)

        # Strategy 2: Article / Section headers
        clauses = self._split_headers(text)
        if len(clauses) >= 2:
            logger.info(f"Strategy 2 (headers): {len(clauses)} clauses")
            return self._finalize(clauses)

        # Strategy 3: lettered sub-clauses — only if 4+ found
        clauses = self._split_lettered(text)
        if len(clauses) >= 4:
            logger.info(f"Strategy 3 (lettered): {len(clauses)} clauses")
            return self._finalize(clauses)

        # Strategy 4: obligation/topic sentence starters
        clauses = self._split_obligations(text)
        if len(clauses) >= 2:
            logger.info(f"Strategy 4 (obligations): {len(clauses)} clauses")
            return self._finalize(clauses)

        # Strategy 5: classic legal phrase starters
        clauses = self._split_starters(text)
        if len(clauses) >= 2:
            logger.info(f"Strategy 5 (starters): {len(clauses)} clauses")
            return self._finalize(clauses)

        # Strategy 6: blank-line paragraphs
        clauses = self._split_paragraphs(text)
        if len(clauses) >= 2:
            logger.info(f"Strategy 6 (paragraphs): {len(clauses)} clauses")
            return self._finalize(clauses)

        # Strategy 7: word-count grouping (last resort)
        clauses = self._split_word_count(text)
        logger.info(f"Strategy 7 (word-count): {len(clauses)} clauses")
        return self._finalize(clauses)

    # ------------------------------------------------------------------ #
    #  Preprocessing                                                       #
    # ------------------------------------------------------------------ #

    def _preprocess(self, text: str) -> str:
        text = re.sub(r"\r\n|\r", "\n", text)
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _reconstruct_paragraphs(self, text: str) -> str:
        """
        Re-insert blank lines at natural paragraph boundaries for OCR text
        that has only single newlines everywhere.
        A new paragraph is inferred when the current line ends with sentence-ending
        punctuation AND the next non-empty line starts with an uppercase letter,
        a digit, or an opening quote/bracket.
        """
        lines = text.split("\n")
        result: List[str] = []
        sentence_end = re.compile(r'[.!?]["\')\]]*\s*$')
        new_para_start = re.compile(r'^[\dA-Z"\'\[(]')

        for i, line in enumerate(lines):
            result.append(line)
            if i >= len(lines) - 1:
                continue
            next_line = lines[i + 1].strip()
            if not line.strip() or not next_line:
                continue
            if sentence_end.search(line.rstrip()) and new_para_start.match(next_line):
                result.append("")

        return "\n".join(result)

    # ------------------------------------------------------------------ #
    #  Strategy 1 — Numbered sections                                      #
    # ------------------------------------------------------------------ #

    def _split_numbered(self, text: str) -> List[str]:
        """
        Detect:
          - Line-start: "1." "2." "1.1" "1.1.1" "1)" restricted to 1-99
          - Inline after sentence-end (OCR wall-of-text): "...clause. 2. Next..."
        """
        pattern = re.compile(
            r"(?:"
            r"(?:(?:^|\n)\s*)"
            r"(?:[1-9]\d?(?:\.\d{1,3}){0,3}[.)]\s)"
            r"|"
            r"(?<=[.!?\"'])\s{1,4}"
            r"(?:[1-9]\d?(?:\.\d{1,3}){0,3}[.)]\s)"
            r")",
            re.MULTILINE,
        )
        positions = [m.start() for m in pattern.finditer(text)]
        if len(positions) < 2:
            return []
        return self._slice(text, positions)

    # ------------------------------------------------------------------ #
    #  Strategy 2 — Article / Section headers                              #
    # ------------------------------------------------------------------ #

    def _split_headers(self, text: str) -> List[str]:
        pattern = re.compile(
            r"(?:^|\n)\s*"
            r"(?:ARTICLE|SECTION|CLAUSE|SCHEDULE|ANNEXURE|PART"
            r"|Article|Section|Clause|Schedule|Annexure|Part)"
            r"\s+[IVXLCDM\d]+[\.:\s]",
            re.MULTILINE,
        )
        positions = [m.start() for m in pattern.finditer(text)]
        if len(positions) < 2:
            return []
        return self._slice(text, positions)

    # ------------------------------------------------------------------ #
    #  Strategy 3 — Lettered sub-clauses                                   #
    # ------------------------------------------------------------------ #

    def _split_lettered(self, text: str) -> List[str]:
        pattern = re.compile(
            r"(?:^|\n)\s*"
            r"(?:[a-z][.)]\s|\([a-z]\)\s|[ivxlcdm]+[.)]\s|\([ivxlcdm]+\)\s)",
            re.IGNORECASE | re.MULTILINE,
        )
        positions = [m.start() for m in pattern.finditer(text)]
        if len(positions) < 4:
            return []
        return self._slice(text, positions)

    # ------------------------------------------------------------------ #
    #  Strategy 4 — Obligation / topic sentence starters                   #
    # ------------------------------------------------------------------ #

    def _split_obligations(self, text: str) -> List[str]:
        """
        Split on legal obligation starters that commonly begin new clauses in
        flat-paragraph contracts (no numbering or headers).
        Must follow a sentence-ending punctuation mark.

        Examples:
          "The Client agrees to pay..."
          "The Service Provider shall provide..."
          "Both parties agree to maintain..."
          "Any delay in payment..."
          "Upon termination of this Agreement..."
        """
        party = (
            r'(?:The\s+)?'
            r'(?:Client|Service\s+Provider|Company|Vendor|Buyer|Seller|'
            r'Employee|Employer|Licensor|Licensee|Contractor|Consultant|'
            r'Parties|Party|Supplier|Customer|Provider|User|Owner|Operator|'
            r'Indemnifying\s+Party|Indemnified\s+Party)'
        )
        obligation_verb = (
            r'(?:agrees?\s+to|shall|must|will|may\s+not|is\s+required\s+to|'
            r'undertakes?\s+to|has\s+the\s+right\s+to|warrants?|represents?|'
            r'acknowledges?|covenants?|is\s+responsible\s+for|is\s+liable)'
        )

        pattern = re.compile(
            r'(?<=[.!?])\s+'
            r'(?='
            + r'(?:' + party + r'\s+' + obligation_verb + r')'
            + r'|(?:(?:Both|Either|All)\s+(?:parties|party)\s+' + obligation_verb + r')'
            + r'|(?:Any\s+(?:delay|breach|failure|notice|dispute|payment|termination|'
            + r'violation|modification|amendment|change|claim|loss|damage)\b)'
            + r'|(?:In\s+(?:case|the\s+event|consideration)\s+of)'
            + r'|(?:Upon\s+(?:termination|expiry|completion|breach|default|receipt|'
            + r'occurrence)\b)'
            + r'|(?:During\s+the\s+(?:term|period|duration|continuance|subsistence)\b)'
            + r'|(?:All\s+(?:disputes?|claims?|notices?|rights?|amounts?)\b)'
            + r'|(?:This\s+(?:Agreement|Contract|Clause|Section)\s+(?:shall|will|is|may)\b)'
            + r'|(?:Each\s+(?:party|parties)\s+' + obligation_verb + r')'
            + r')',
            re.IGNORECASE,
        )

        positions = [m.start() for m in pattern.finditer(text)]
        if len(positions) < 2:
            return []
        return self._slice(text, positions)

    # ------------------------------------------------------------------ #
    #  Strategy 5 — Classic legal phrase starters                          #
    # ------------------------------------------------------------------ #

    def _split_starters(self, text: str) -> List[str]:
        pattern = re.compile(
            r"(?:^|\n)\s*"
            r"(?:Provided\s+(?:that|however|always|further)"
            r"|Notwithstanding\s+(?:anything|the\s+(?:foregoing|above|provisions))"
            r"|Subject\s+to"
            r"|Without\s+(?:prejudice|limiting)"
            r"|For\s+the\s+purposes?\s+of"
            r"|In\s+the\s+event"
            r"|Except\s+(?:as|where|to\s+the\s+extent)"
            r"|Unless\s+otherwise"
            r"|Save\s+(?:as|and\s+except)"
            r"|Furthermore|Moreover|Additionally|Consequently)",
            re.IGNORECASE | re.MULTILINE,
        )
        positions = [m.start() for m in pattern.finditer(text)]
        if len(positions) < 2:
            return []
        return self._slice(text, positions)

    # ------------------------------------------------------------------ #
    #  Strategy 6 — Paragraph splitting                                    #
    # ------------------------------------------------------------------ #

    def _split_paragraphs(self, text: str) -> List[str]:
        parts = re.split(r"\n\s*\n", text)
        return [p.strip() for p in parts if len(p.strip()) >= 50]

    # ------------------------------------------------------------------ #
    #  Strategy 7 — Word-count grouping (last resort)                      #
    # ------------------------------------------------------------------ #

    def _split_word_count(self, text: str) -> List[str]:
        """
        Split into ~TARGET_WORDS_PER_CLAUSE chunks at the nearest sentence
        boundary.  No capital-letter requirement so it works on OCR-garbled text.
        """
        raw_parts = re.split(r'(?<=[.!?])\s+', text)
        sentences = [s.strip() for s in raw_parts if len(s.strip().split()) >= 3]

        if len(sentences) < 2:
            words = text.split()
            return [
                " ".join(words[i: i + self.TARGET_WORDS_PER_CLAUSE])
                for i in range(0, len(words), self.TARGET_WORDS_PER_CLAUSE)
                if words[i: i + self.TARGET_WORDS_PER_CLAUSE]
            ]

        clauses: List[str] = []
        current: List[str] = []
        current_wc = 0

        for sentence in sentences:
            wc = len(sentence.split())
            current.append(sentence)
            current_wc += wc
            if current_wc >= self.TARGET_WORDS_PER_CLAUSE:
                clauses.append(" ".join(current))
                current = []
                current_wc = 0

        if current:
            clauses.append(" ".join(current))

        return clauses

    # ------------------------------------------------------------------ #
    #  Helpers                                                             #
    # ------------------------------------------------------------------ #

    def _slice(self, text: str, positions: List[int]) -> List[str]:
        """Slice text at the given positions and return non-empty segments."""
        positions = sorted(set(positions))
        segments: List[str] = []

        if positions[0] > 50:
            preamble = text[: positions[0]].strip()
            if len(preamble) >= 50:
                segments.append(preamble)

        for i, pos in enumerate(positions):
            end = positions[i + 1] if i + 1 < len(positions) else len(text)
            segment = text[pos:end].strip()
            if segment:
                segments.append(segment)

        return segments

    def _finalize(self, clauses: List[str]) -> List[str]:
        """
        Post-process:
        - Drop fragments < 30 chars
        - Merge tiny fragments (< 120 chars, not self-numbered) onto previous
        """
        filtered = [c.strip() for c in clauses if len(c.strip()) >= 30]

        merged: List[str] = []
        for clause in filtered:
            is_numbered_start = bool(re.match(r"^[1-9]\d?[\.\)]\s", clause))
            if merged and len(clause) < 120 and not is_numbered_start:
                merged[-1] = merged[-1] + "\n\n" + clause
            else:
                merged.append(clause)

        return merged
