"""POST/GET /api/analyze/{document_id} — runs the AI + pricing-DB + anomaly
pipeline on a previously uploaded document, and GET /api/report/{document_id}
for the downloadable PDF. Also exposes a small debug utility endpoint for
the pricing database itself.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.models.schemas import AnalysisResult
from app.services import gemini_service, pricing_reference, report_service
from app.services.anomaly_detector import build_analyzed_line_items
from app.store import document_store

router = APIRouter(prefix="/api", tags=["analyze"])


@router.post("/analyze/{document_id}", response_model=AnalysisResult)
def analyze_document(document_id: str) -> AnalysisResult:
    document = document_store.get_document(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found. Upload it first via /api/upload.")

    try:
        parsed = gemini_service.extract_and_explain_line_items(document["raw_text"])
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI analysis failed: {exc}") from exc

    raw_items = parsed.get("line_items", [])
    for item in raw_items:
        item.setdefault("raw_text", item.get("description", ""))

    analyzed_items = build_analyzed_line_items(raw_items)

    total_billed = sum(i.total_price for i in analyzed_items)
    total_expected = sum(
        (i.expected_price_high if i.expected_price_high else i.total_price) for i in analyzed_items
    )
    estimated_overbilling = round(total_billed - total_expected, 2)

    flagged_summary_lines = [
        f"- {i.description}: ${i.total_price:,.2f} — " + ", ".join(f.type.value for f in i.flags)
        for i in analyzed_items
        if i.flags
    ]

    try:
        narrative = gemini_service.generate_summary_narrative(
            provider_name=parsed.get("provider_name"),
            total_billed=total_billed,
            total_expected=total_expected,
            overbilling=estimated_overbilling,
            flagged_items_text="\n".join(flagged_summary_lines),
        )
    except Exception:
        narrative = (
            f"{len(flagged_summary_lines)} of {len(analyzed_items)} line items were flagged "
            "for review. See the itemized table below for details."
        )

    result = AnalysisResult(
        document_id=document_id,
        provider_name=parsed.get("provider_name"),
        date_of_service=parsed.get("date_of_service"),
        line_items=analyzed_items,
        total_billed=round(total_billed, 2),
        total_expected=round(total_expected, 2),
        estimated_overbilling=estimated_overbilling,
        summary_narrative=narrative,
        report_url=f"/api/report/{document_id}",
    )

    document_store.save_analysis(document_id, result.model_dump())
    report_service.generate_report(result)
    return result


@router.get("/analyze/{document_id}", response_model=AnalysisResult)
def get_analysis(document_id: str) -> AnalysisResult:
    analysis = document_store.get_analysis(document_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="No analysis found for this document yet.")
    return AnalysisResult(**analysis)


@router.get("/report/{document_id}")
def get_report(document_id: str):
    report_path = report_service.REPORTS_DIR / f"{document_id}.pdf"
    if not report_path.exists():
        raise HTTPException(status_code=404, detail="Report not found. Run /api/analyze first.")
    return FileResponse(report_path, media_type="application/pdf", filename=f"medbill-guard-report-{document_id}.pdf")


@router.get("/pricing/{cpt_code}")
def get_pricing(cpt_code: str):
    """Debug/utility endpoint: returns the cached reference price for a CPT/HCPCS
    code, syncing live from CMS PFS if it isn't cached yet."""
    result = pricing_reference.lookup_reference_price(description="", cpt_code=cpt_code)
    if not result:
        raise HTTPException(status_code=404, detail=f"No reference price found for code {cpt_code}.")
    return result
