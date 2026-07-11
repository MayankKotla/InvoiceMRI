"""Merges AI-derived line items with rule-based anomaly checks.

Deterministic checks (price outliers vs. reference data, duplicate charges,
quantity mismatches) are computed here in plain Python so they're consistent
and explainable. AI-derived flags (upcoding/unbundling/phantom_charge) come
in already attached from gemini_service and are merged in as-is.
"""
from __future__ import annotations

import uuid
from collections import defaultdict

from app.models.schemas import AnalyzedLineItem, Confidence, Flag, FlagType
from app.services.pricing_reference import lookup_reference_price

PRICE_OUTLIER_HIGH_MULTIPLIER = 1.5  # billed > 1.5x reference high => flag
PRICE_OUTLIER_SEVERE_MULTIPLIER = 3.0  # billed > 3x reference high => high confidence
QUANTITY_MISMATCH_THRESHOLD = 3  # >3 units of a normally-single service is suspicious


def _normalize_desc(description: str) -> str:
    return " ".join(description.lower().split())


def build_analyzed_line_items(raw_ai_items: list[dict]) -> list[AnalyzedLineItem]:
    """Takes the raw list of dicts from gemini_service.extract_and_explain_line_items
    and produces fully analyzed line items with merged rule-based + AI flags."""
    items: list[AnalyzedLineItem] = []

    for raw in raw_ai_items:
        description = raw.get("description", "").strip() or "Unknown item"
        quantity = float(raw.get("quantity") or 1)
        unit_price = float(raw.get("unit_price") or 0)
        total_price = float(raw.get("total_price") or (unit_price * quantity))

        # Expected price ALWAYS comes from the real pricing database (CMS PFS-backed),
        # never from the AI — see docs/PRD.md Section 6.4. No match => no reference
        # (0/0), surfaced to the user as "no reference available" rather than guessed.
        ref = lookup_reference_price(description, raw.get("billing_code"))
        expected_low = float(ref["low"]) if ref else 0.0
        expected_high = float(ref["high"]) if ref else 0.0
        pricing_source = ref["source"] if ref else None

        variance_pct = 0.0
        if expected_high > 0:
            variance_pct = round(((total_price - expected_high) / expected_high) * 100, 1)

        flags: list[Flag] = []

        # --- Rule-based: price outlier vs. reference/AI-estimated range ---
        if expected_high > 0 and total_price > expected_high * PRICE_OUTLIER_HIGH_MULTIPLIER:
            confidence = (
                Confidence.HIGH
                if total_price > expected_high * PRICE_OUTLIER_SEVERE_MULTIPLIER
                else Confidence.MEDIUM
            )
            flags.append(
                Flag(
                    type=FlagType.PRICE_OUTLIER,
                    confidence=confidence,
                    reason=(
                        f"Billed ${total_price:,.2f} vs. an expected fair-price range of "
                        f"${expected_low:,.2f}-${expected_high:,.2f}."
                    ),
                )
            )

        # --- Rule-based: quantity mismatch ---
        if quantity > QUANTITY_MISMATCH_THRESHOLD:
            flags.append(
                Flag(
                    type=FlagType.QUANTITY_MISMATCH,
                    confidence=Confidence.LOW,
                    reason=f"Quantity of {quantity:g} is unusually high for a single visit — worth confirming.",
                )
            )

        # --- AI-derived flags (upcoding / unbundling / phantom_charge) ---
        ai_flag_types = raw.get("ai_flags") or []
        ai_flag_reason = raw.get("ai_flag_reason")
        for ft in ai_flag_types:
            try:
                flag_type = FlagType(ft)
            except ValueError:
                continue
            flags.append(
                Flag(
                    type=flag_type,
                    confidence=Confidence.MEDIUM,
                    reason=ai_flag_reason or "Flagged by AI review of the full bill context.",
                )
            )

        items.append(
            AnalyzedLineItem(
                id=str(uuid.uuid4()),
                raw_text=raw.get("raw_text", description),
                description=description,
                billing_code=raw.get("billing_code"),
                quantity=quantity,
                unit_price=unit_price,
                total_price=total_price,
                plain_english_explanation=raw.get("plain_english_explanation", ""),
                expected_price_low=expected_low,
                expected_price_high=expected_high,
                pricing_source=pricing_source,
                variance_pct=variance_pct,
                flags=flags,
            )
        )

    _flag_duplicates(items)
    return items


def _flag_duplicates(items: list[AnalyzedLineItem]) -> None:
    """Second pass: flag line items that share a normalized description,
    quantity, and unit price with another item (likely double-billing)."""
    groups: dict[tuple, list[AnalyzedLineItem]] = defaultdict(list)
    for item in items:
        key = (_normalize_desc(item.description), item.quantity, item.unit_price)
        groups[key].append(item)

    for key, group in groups.items():
        if len(group) > 1:
            for item in group:
                item.flags.append(
                    Flag(
                        type=FlagType.DUPLICATE,
                        confidence=Confidence.MEDIUM,
                        reason=f"This exact charge appears {len(group)} times on this bill.",
                    )
                )
