"""All Gemini (LLM) calls: structuring raw OCR text into line items, plain
English explanations, fair-price estimation, and AI-assisted reasoning about
upcoding / unbundling / phantom charges. Rule-based checks (duplicates,
quantity thresholds, reference-price outliers) live in anomaly_detector.py —
this module is only the part that genuinely needs an LLM.
"""
from __future__ import annotations

import json
import re

import google.generativeai as genai

from app.core.config import settings

_configured = False


def _ensure_configured() -> None:
    global _configured
    if not _configured:
        if not settings.gemini_api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Add it to backend/.env (see .env.example)."
            )
        genai.configure(api_key=settings.gemini_api_key)
        _configured = True


LINE_ITEM_PROMPT = """You are a medical billing analyst helping a patient understand an itemized bill.

Below is raw OCR-extracted text from a medical bill. Extract every distinct billable line item
(service, procedure, supply, medication, or fee). Ignore headers, totals, insurance/payment info,
and patient demographic info — only return actual charged line items.

For EACH line item, return an object with these exact fields:
- "description": short human-readable name of the item (clean up OCR noise)
- "billing_code": the CPT/HCPCS/revenue code if visible on the bill, else null. Extract this
  carefully — it is used to look up the item's real expected price in an external pricing
  database, NOT estimated by you.
- "quantity": numeric quantity (default 1 if not specified)
- "unit_price": numeric price per unit in dollars (no $ sign)
- "total_price": numeric total price for this line in dollars
- "plain_english_explanation": 1-2 plain-English sentences explaining what this item/service is,
  written for someone with no medical background
- "ai_flags": an array of zero or more of ["upcoding", "unbundling", "phantom_charge"] — only
  include a flag if you have a real, specific reason to suspect it based on the bill's context
  (e.g. a code implying more complex service than context supports, services that are normally
  billed as one bundle appearing separately, or a charge with no discernible connection to any
  documented service). Do not flag speculatively.
- "ai_flag_reason": if ai_flags is non-empty, a one-sentence plain-English reason. Else null.

Do NOT estimate or invent a fair price for any item — expected pricing is looked up separately
from a real pricing database, not from you. Your job is structuring, explaining, and reasoning
about upcoding/unbundling/phantom-charge context only.

Also return top-level fields:
- "provider_name": provider/hospital name if identifiable in the text, else null
- "date_of_service": date if identifiable (any format), else null

Return ONLY valid JSON (no markdown fences) in this exact shape:
{{
  "provider_name": string|null,
  "date_of_service": string|null,
  "line_items": [ {{...fields above...}}, ... ]
}}

BILL TEXT:
---
{bill_text}
---
"""


def _extract_json(text: str) -> dict:
    """Gemini sometimes wraps JSON in markdown fences despite instructions; strip them."""
    cleaned = text.strip()
    cleaned = re.sub(r"^```(json)?", "", cleaned).strip()
    cleaned = re.sub(r"```$", "", cleaned).strip()
    return json.loads(cleaned)


def extract_and_explain_line_items(bill_text: str) -> dict:
    """Single LLM call that structures the bill, explains each item in plain
    English, estimates a fair price range, and flags obvious upcoding /
    unbundling / phantom-charge concerns. Returns the parsed dict described
    in LINE_ITEM_PROMPT's docstring."""
    _ensure_configured()
    model = genai.GenerativeModel(settings.gemini_model)
    prompt = LINE_ITEM_PROMPT.format(bill_text=bill_text[:15000])
    response = model.generate_content(
        prompt,
        generation_config={"response_mime_type": "application/json", "temperature": 0.2},
    )
    return _extract_json(response.text)


SUMMARY_PROMPT = """You are summarizing a medical bill analysis for a patient in plain English.

Provider: {provider_name}
Total billed: ${total_billed:.2f}
Total expected (fair-price estimate): ${total_expected:.2f}
Estimated overbilling: ${overbilling:.2f}

Top flagged items:
{flagged_items_text}

Write a short (3-5 sentence) narrative summary a patient could read in 15 seconds, in plain
English, highlighting the most concerning items and a neutral, non-alarmist tone. Do not assert
fraud definitively — frame findings as "worth asking your provider about." Return plain text only,
no markdown.
"""


def generate_summary_narrative(
    provider_name: str | None,
    total_billed: float,
    total_expected: float,
    overbilling: float,
    flagged_items_text: str,
) -> str:
    _ensure_configured()
    model = genai.GenerativeModel(settings.gemini_model)
    prompt = SUMMARY_PROMPT.format(
        provider_name=provider_name or "Unknown provider",
        total_billed=total_billed,
        total_expected=total_expected,
        overbilling=overbilling,
        flagged_items_text=flagged_items_text or "None significant.",
    )
    response = model.generate_content(prompt, generation_config={"temperature": 0.3})
    return response.text.strip()
