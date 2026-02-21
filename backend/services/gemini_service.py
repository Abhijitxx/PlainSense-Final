"""
Gemini Integration Service
Handles communication with Google Gemini API for clause simplification and risk analysis
"""

import logging
import os
import json
import asyncio
import time
import re
from typing import Dict, Any, Optional
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class GeminiService:
    """
    Service for interacting with Google Gemini API.
    Handles clause simplification, translation, and risk analysis.
    """
    
    def __init__(self):
        """Initialize Gemini service with API configuration."""
        self.api_key = os.getenv("GEMINI_API_KEY")
        
        if not self.api_key:
            logger.warning("GEMINI_API_KEY not found in environment variables")
            self.client = None
        else:
            self.client = genai.Client(api_key=self.api_key)
            logger.info("Gemini API configured successfully")
        
        # Model configuration — ordered by free-tier quota availability
        # gemini-2.5-flash:      working on current key
        # gemini-2.0-flash-lite: 30 RPM / 1500 RPD (fallback)
        # gemini-2.0-flash:      15 RPM / 1500 RPD (fallback)
        self.model_candidates = [
            "gemini-2.5-flash",
            "gemini-2.0-flash-lite",
            "gemini-2.0-flash",
        ]
        self.model_name = self.model_candidates[0]   # active model
        self.generation_config = {
            "temperature": 0.15,
            "top_p": 0.9,
            "top_k": 40,
            "max_output_tokens": 8192,
        }

        # Language mapping
        self.language_map = {
            "en": "Plain English",
            "ta": "Tamil",
            "hi": "Hindi",
            "mr": "Marathi",
            "te": "Telugu",
            "kn": "Kannada",
        }

        # Token limits
        self.max_clause_length = 6000  # Characters per clause

        # Retry config — free tier resets per-minute, so 15s / 30s gaps are enough
        self.max_retries = 3
        self.retry_delays = [15, 30, 60]   # seconds between attempts
    
    async def simplify_and_analyze(
        self,
        clause: str,
        target_language: str = "en"
    ) -> Dict[str, Any]:
        """
        Simplify a legal clause and analyze it for risks.
        
        Args:
            clause: Original legal clause text
            target_language: Target language code (en, ta, hi)
            
        Returns:
            Dictionary with simplified text, translation, and risks
        """
        if not self.api_key:
            raise ValueError("Gemini API key not configured")
        
        # Truncate if too long
        if len(clause) > self.max_clause_length:
            logger.warning(f"Clause truncated from {len(clause)} to {self.max_clause_length} chars")
            clause = clause[:self.max_clause_length]
        
        # Build the prompt
        prompt = self._build_prompt(clause, target_language)

        # Call Gemini API with retry on rate-limit errors
        last_error = None
        for attempt in range(self.max_retries):
            try:
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(
                    None,
                    self._call_gemini,
                    prompt
                )
                result = self._parse_response(response, target_language)
                return result

            except Exception as e:
                last_error = e
                err_str = str(e)

                # Detect quota / rate-limit (HTTP 429)
                is_rate_limit = "429" in err_str or "quota" in err_str.lower() or "rate" in err_str.lower()

                if is_rate_limit and attempt < self.max_retries - 1:
                    wait = self.retry_delays[attempt]
                    logger.warning(f"Rate limit hit (attempt {attempt + 1}), retrying in {wait}s…")
                    await asyncio.sleep(wait)
                    continue

                # Non-retryable or exhausted retries
                logger.error(f"Gemini API error (attempt {attempt + 1}): {err_str[:200]}")
                break

        # All attempts failed — return a clear error, NOT the original text
        err_summary = str(last_error)[:300] if last_error else "Unknown error"
        return {
            "simplified": "[Simplification unavailable — Gemini API error. See risk section for details.]",
            "translation": "",
            "risks": [f"API Error: {err_summary}"]
        }
    
    def _build_prompt(self, clause: str, target_language: str) -> str:
        """Build the prompt for Gemini API."""
        target_lang_name = self.language_map.get(target_language, "Plain English")
        translate_instruction = (
            f'Translate the simplified version into {target_lang_name}. '
            f'Use a colloquial, conversational tone — write as a friend would explain it '
            f'to another person in everyday spoken {target_lang_name}. '
            f'Avoid formal, literary, or bureaucratic language. '
            f'Keep all names, numbers, dates, and amounts exactly as they appear.'
            if target_language != "en"
            else 'Leave "translation" as an empty string.'
        )

        prompt = f"""You are a plain-English rewriting expert for legal documents.
Your job is to COMPLETELY REWRITE dense legal text so that anyone with a high-school
education can understand it instantly.

LEGAL CLAUSE:
---
{clause}
---

STRICT REWRITING RULES — follow every one:
1. Write SHORT sentences — 15-20 words maximum each.
2. Use everyday vocabulary. Replace legal jargon completely:
   - "hereinafter" → "from now on called"
   - "notwithstanding" → "even if" / "regardless of"
   - "indemnify" → "pay for any losses caused by"
   - "pursuant to" → "under" / "following"
   - "whereas" → remove or use "because"
   - "shall" → "must" or "will"
   - "the party of the first part" → use their actual name
3. Use ACTIVE voice: "AlphaTech must pay" not "Payment shall be made by AlphaTech".
4. Keep ALL names, dates, numbers, amounts, percentages EXACTLY as written.
5. Break every long compound sentence into 2-4 short ones.
6. Cover ALL the same points as the original — do not omit anything.
7. Do NOT start sentences with "This clause states…" or "This means…" — just say it directly.
8. Target reading level: Grade 8.

RISK ANALYSIS — flag anything that could hurt a non-lawyer signing this:
- Financial obligations, penalties, or fees
- Automatic renewals or hard-to-exit clauses
- One-sided rights (only the company can change terms)
- Liability caps or indemnification requirements
- Restrictive covenants (non-compete, non-solicitation)
- Unusual termination conditions
- Arbitration or jurisdiction clauses that limit rights
- Waiver of legal rights

TRANSLATION: {translate_instruction}

Respond ONLY with a valid JSON object — no markdown, no code fences, no extra text:
{{
    "simplified": "Your completely rewritten plain-English version here. Multiple short sentences.",
    "translation": "{target_lang_name} translation here, or empty string.",
    "risks": ["Specific risk 1 with plain explanation", "Specific risk 2…"]
}}"""

        return prompt
    
    def _call_gemini(self, prompt: str) -> str:
        """Make synchronous Gemini call, rotating through model candidates on quota errors."""
        last_error = None
        for model in self.model_candidates:
            try:
                response = self.client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=self.generation_config["temperature"],
                        top_p=self.generation_config["top_p"],
                        top_k=self.generation_config["top_k"],
                        max_output_tokens=self.generation_config["max_output_tokens"],
                    ),
                )
                if model != self.model_name:
                    logger.info(f"Model fallback succeeded: using {model}")
                    self.model_name = model   # promote for subsequent calls this session
                return response.text if response.text else ""
            except Exception as e:
                err_str = str(e)
                is_quota = "429" in err_str or "quota" in err_str.lower() or "rate" in err_str.lower() or "expired" in err_str.lower()
                if is_quota:
                    logger.warning(f"Model {model} quota/expired — trying next candidate")
                    last_error = e
                    continue
                # Non-quota error — raise immediately
                raise
        raise last_error or RuntimeError("All model candidates exhausted")
    
    def _parse_response(self, response_text: str, target_language: str) -> Dict[str, Any]:
        """Parse Gemini response into structured format."""
        # Default response
        default_response = {
            "simplified": "",
            "translation": "",
            "risks": []
        }
        
        if not response_text:
            logger.warning("Empty response from Gemini")
            return default_response
        
        try:
            # Clean the response text
            cleaned = response_text.strip()
            
            # Remove markdown code blocks if present
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.startswith("```"):
                cleaned = cleaned[3:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            
            cleaned = cleaned.strip()
            
            # Parse JSON
            result = json.loads(cleaned)
            
            # Validate structure
            if not isinstance(result, dict):
                raise ValueError("Response is not a dictionary")
            
            # Ensure required fields exist
            simplified = result.get("simplified", "")
            translation = result.get("translation", "")
            risks = result.get("risks", [])
            
            # Clean up risks if it's not a list
            if not isinstance(risks, list):
                risks = [str(risks)] if risks else []
            
            # For English target, clear translation
            if target_language == "en":
                translation = ""
            
            return {
                "simplified": simplified,
                "translation": translation,
                "risks": risks
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response as JSON: {str(e)}")
            logger.debug(f"Response text: {response_text[:500]}")
            
            # Try to extract useful content even if JSON parsing fails
            return self._extract_from_text(response_text, target_language)
    
    def _extract_from_text(self, text: str, target_language: str) -> Dict[str, Any]:
        """Fallback: Extract information from non-JSON response."""
        result = {
            "simplified": "",
            "translation": "",
            "risks": []
        }
        
        # Try to find simplified section
        if "simplified" in text.lower():
            match = re.search(r'"simplified"\s*:\s*"([^"]*)"', text, re.DOTALL)
            if match:
                result["simplified"] = match.group(1)
        
        # Try to find risks
        risk_matches = re.findall(r'"([^"]*(?:risk|concern|warning|caution)[^"]*)"', text, re.IGNORECASE)
        if risk_matches:
            result["risks"] = risk_matches[:5]  # Limit to 5 risks
        
        # If still no simplified text, use a portion of the response
        if not result["simplified"]:
            result["simplified"] = text[:500] if len(text) > 500 else text
        
        return result
    
    async def simplify_all_clauses(
        self,
        clauses: list,
        target_language: str = "en"
    ) -> list:
        """
        Simplify and analyze ALL clauses in a SINGLE Gemini API call.
        Reduces N clause calls to 1 call per document — critical for free-tier quota.
        Returns a list of dicts: [{simplified, translation, risks}, ...]
        """
        if not self.api_key:
            raise ValueError("Gemini API key not configured")

        target_lang_name = self.language_map.get(target_language, "Plain English")

        # Truncate each clause individually
        truncated = [c[:self.max_clause_length] for c in clauses]
        clauses_json = json.dumps(
            [{"id": i + 1, "text": t} for i, t in enumerate(truncated)],
            ensure_ascii=False,
        )

        translate_instruction = (
            f'For each clause, also translate the simplified version into '
            f'colloquial, conversational {target_lang_name}. '
            f'Write as a friend explaining in everyday spoken {target_lang_name}. '
            f'Fill each "translation" field.'
            if target_language != "en"
            else 'Leave all "translation" fields as empty strings "".'
        )

        prompt = f"""You are a plain-English rewriting expert for legal documents.
Rewrite EACH of the following legal clauses so that anyone with a Grade 8 reading level can understand it instantly.

INPUT CLAUSES (JSON array):
{clauses_json}

For EVERY clause apply these rules:
1. Write SHORT sentences — 15-20 words maximum each.
2. Replace ALL legal jargon completely:
   - "hereinafter" → "from now on called"  |  "notwithstanding" → "even if"
   - "indemnify" → "pay for losses caused by"  |  "pursuant to" → "under"
   - "whereas" → remove or use "because"  |  "shall" → "must" or "will"
3. Use ACTIVE voice: "AlphaTech must pay" not "Payment shall be made by AlphaTech".
4. Keep ALL names, dates, numbers, amounts, percentages EXACTLY as written.
5. Break every long sentence into 2-4 short ones.
6. Cover ALL the same points — do not omit anything.
7. Do NOT start with "This clause states…" or "This means…" — say it directly.

RISK ANALYSIS — for each clause flag anything harmful to a non-lawyer:
financial obligations, penalties, automatic renewals, one-sided rights,
liability caps, non-compete / non-solicitation, unusual termination, arbitration, waiver of rights.

TRANSLATION: {translate_instruction}

Respond ONLY with a valid JSON array — one object per input clause, SAME ORDER, NO extras:
[
  {{
    "id": 1,
    "simplified": "Rewritten plain-English text here.",
    "translation": "Translation here or empty string.",
    "risks": ["Risk 1 plain description", "Risk 2…"]
  }},
  ...
]
No markdown, no code fences, no explanation — only the JSON array."""

        last_error = None
        for attempt in range(self.max_retries):
            try:
                loop = asyncio.get_event_loop()
                response_text = await loop.run_in_executor(None, self._call_gemini, prompt)

                cleaned = response_text.strip()
                if cleaned.startswith("```json"):
                    cleaned = cleaned[7:]
                if cleaned.startswith("```"):
                    cleaned = cleaned[3:]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                cleaned = cleaned.strip()

                results = json.loads(cleaned)
                if not isinstance(results, list):
                    raise ValueError("Response is not a JSON array")

                # Map by id, fall back to positional order
                output = []
                for i in range(len(clauses)):
                    item = next((r for r in results if r.get("id") == i + 1), None)
                    if item is None and i < len(results):
                        item = results[i]
                    if item:
                        risks = item.get("risks", [])
                        if not isinstance(risks, list):
                            risks = [str(risks)] if risks else []
                        output.append({
                            "simplified": item.get("simplified", ""),
                            "translation": item.get("translation", "") if target_language != "en" else "",
                            "risks": risks,
                        })
                    else:
                        output.append({"simplified": "", "translation": "", "risks": []})
                return output

            except Exception as e:
                last_error = e
                err_str = str(e)
                is_rate_limit = (
                    "429" in err_str
                    or "quota" in err_str.lower()
                    or "rate" in err_str.lower()
                )
                if is_rate_limit and attempt < self.max_retries - 1:
                    wait = self.retry_delays[attempt]
                    logger.warning(
                        f"Rate limit on batch simplification (attempt {attempt + 1}), "
                        f"retrying in {wait}s…"
                    )
                    await asyncio.sleep(wait)
                    continue
                logger.error(f"Batch simplification error (attempt {attempt + 1}): {str(e)[:200]}")
                break

        err_summary = str(last_error)[:200] if last_error else "Unknown error"
        return [
            {
                "simplified": "[Simplification unavailable — API error]",
                "translation": "",
                "risks": [f"API Error: {err_summary}"],
            }
            for _ in clauses
        ]

    async def translate_clauses(
        self,
        simplified_texts: list,
        target_language: str
    ) -> list:
        """
        Translate a batch of simplified clause texts in a single Gemini call.
        Returns a list of translations in the same order as input.
        """
        if not self.api_key:
            raise ValueError("Gemini API key not configured")

        lang_name = self.language_map.get(target_language, target_language)
        texts_json = json.dumps(simplified_texts, ensure_ascii=False)

        prompt = (
            f"Translate each of the following plain-English legal summaries into "
            f"colloquial, conversational {lang_name}.\n"
            f"Write as a friend explaining to another person in everyday spoken {lang_name}.\n"
            f"Avoid formal, bureaucratic, or literary language.\n"
            f"Keep all names, numbers, dates, and amounts exactly as they appear.\n\n"
            f"Input texts (JSON array):\n{texts_json}\n\n"
            f"Respond ONLY with a valid JSON array of translated strings, one per input, "
            f"in the same order. No markdown, no code fences, no extra text.\n"
            f'Example: ["translation 1", "translation 2"]'
        )

        last_error = None
        for attempt in range(self.max_retries):
            try:
                loop = asyncio.get_event_loop()
                response_text = await loop.run_in_executor(None, self._call_gemini, prompt)

                cleaned = response_text.strip()
                if cleaned.startswith("```json"):
                    cleaned = cleaned[7:]
                if cleaned.startswith("```"):
                    cleaned = cleaned[3:]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                cleaned = cleaned.strip()

                translations = json.loads(cleaned)
                if isinstance(translations, list):
                    # Ensure same length as input
                    while len(translations) < len(simplified_texts):
                        translations.append("")
                    return translations[:len(simplified_texts)]
                raise ValueError("Response is not a list")

            except Exception as e:
                last_error = e
                err_str = str(e)
                is_rate_limit = (
                    "429" in err_str
                    or "quota" in err_str.lower()
                    or "rate" in err_str.lower()
                )
                if is_rate_limit and attempt < self.max_retries - 1:
                    wait = self.retry_delays[attempt]
                    logger.warning(f"Rate limit on translation (attempt {attempt + 1}), retrying in {wait}s…")
                    await asyncio.sleep(wait)
                    continue
                logger.error(f"Translation error (attempt {attempt + 1}): {str(e)[:200]}")
                break

        return [""] * len(simplified_texts)

    async def test_connection(self) -> bool:
        """Test if Gemini API is properly configured and accessible."""
        if not self.api_key:
            return False
        
        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                self._call_gemini,
                "Respond with just the word 'OK' if you receive this."
            )
            return "OK" in response or "ok" in response.lower()
        except Exception as e:
            logger.error(f"Gemini connection test failed: {str(e)}")
            return False
