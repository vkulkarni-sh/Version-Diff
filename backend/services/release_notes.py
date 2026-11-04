"""
Release-notes generation for OASYS Version Diff.

Given a Source→Destination range, produces a downloadable, release-notes-style
**PDF**:
  1. Claude writes a grounded Overview + themed Key Highlights (JSON), citing
     ticket keys — no invented tickets. Skipped gracefully if no ANTHROPIC key.
  2. ReportLab renders a branded PDF: title, source→dest, generation date and
     totals, the prose, then every version's Bug Fixes / Enhancements as
     bullet lists with clickable Jira links.

The PDF is written to ``data/exports/<id>.pdf`` and served by the download
endpoint. Generation is grounded in the same structured diff the /diff endpoint
returns, so the ticket listing is authoritative.
"""
from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import datetime, timezone
from functools import partial
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm

import config
from services import version_diff

log = logging.getLogger(__name__)

EXPORTS_DIR = config.DATA_DIR / "exports"

# OASYS palette (matches the frontend / brand)
_VIOLET = colors.HexColor("#6d3eff")
_VIOLET_LT = colors.HexColor("#a78bfa")
_ROSE = colors.HexColor("#e11d48")
_EMERALD = colors.HexColor("#059669")
_SLATE = colors.HexColor("#334155")
_MUTED = colors.HexColor("#64748b")


# --------------------------------------------------------------------------- #
# Product branding — version naming convention
#   major 2-7  -> "Amelia"  (e.g. Core-7.3.6 -> "Amelia 7.3.6")
#   major 1 or 8+ -> "OASYS" (OASYS rebrand restarted numbering at 1.x; uses
#                             the version's oasys_label when present)
# --------------------------------------------------------------------------- #
def _product(label: str) -> str | None:
    """Brand name for a version line from its major number, or None if unknown."""
    m = re.search(r"\d+", label or "")
    if not m:
        return None
    major = int(m.group(0))
    if major == 1 or major >= 8:
        return "OASYS"
    if 2 <= major <= 7:
        return "Amelia"
    return None


def _brand(v: dict) -> str:
    """Human, brand-prefixed version name per the Amelia/OASYS convention.

    'Core-7.3.6' -> 'Amelia 7.3.6'; a V1/V8 line -> its 'OASYS x.y.z' (the OASYS
    marketing number from oasys_label, which differs from the Jira Core-1.x
    number). Unknown majors fall back to the raw label.
    """
    label = (v.get("label") or "").strip()
    product = _product(label)
    if not product:
        return label
    if product == "OASYS":
        oasys = (v.get("oasys_label") or "").strip()
        if oasys:
            return oasys if oasys.upper().startswith("OASYS") else f"OASYS {oasys}"
    ver = re.sub(r"^[^0-9]*", "", label)  # strip 'Core-', leading 'V', etc.
    return f"{product} {ver}".strip() if ver else label


_RN_SYSTEM = (
    "You are a technical writer producing customer-facing release notes for the "
    "SoundHound OASYS platform. You are given every bug fix and enhancement "
    "delivered between a source release and a destination release. Write:\n"
    "  1. a 'summary' — a clear 3-6 sentence narrative of WHAT CHANGED between "
    "the source and destination version: the main themes of the fixes and "
    "improvements and their customer impact.\n"
    "  2. 'highlights' — 5-12 bullets grouping related changes into themes, each "
    "leading with impact.\n"
    "Rules:\n"
    "- Ground EVERYTHING in the provided tickets. Never invent tickets, numbers, "
    "or features.\n"
    "- Cite ticket keys in parentheses where relevant, e.g. (AM5-18731).\n"
    "- Version naming: refer to 7.x (and earlier) releases as 'Amelia' "
    "(e.g. 'Amelia 7.3.6') and 1.x or 8.x releases as 'OASYS' (e.g. 'OASYS 1.1.0'). "
    "Never call a 7.x release OASYS, or a 1.x/8.x release Amelia.\n"
    "Return ONLY valid JSON, no markdown fences, exactly:\n"
    '{"summary": "3-6 sentence paragraph", "highlights": ["bullet", "bullet", ...]}'
)


def _fallback_summary(d: dict) -> str:
    """Deterministic summary so the PDF ALWAYS states what changed, even when the
    AI call is unavailable or fails."""
    n = len(d["range_keys"])
    vers = " through ".join([_brand(d["source"]), _brand(d["destination"])]) if n > 1 else _brand(d["source"])
    return (
        f"This release rolls up {d['total_bugs']} bug fixes and "
        f"{d['total_enhancements']} enhancements delivered across {n} "
        f"release{'s' if n != 1 else ''} ({vers}). See the detailed changes below, "
        f"grouped by version, for the full list of tickets."
    )


def _prose(d: dict) -> dict:
    """{summary, highlights[]}. Always returns a non-empty summary — AI-written
    when possible, otherwise a deterministic fallback."""
    fallback = {"summary": _fallback_summary(d), "highlights": [], "ai": False}
    if not config.anthropic_configured():
        return fallback
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY, timeout=180.0, max_retries=2)
        msg = client.messages.create(
            model=config.VERSION_DIFF_MODEL,
            max_tokens=3000,
            system=_RN_SYSTEM,
            messages=[{"role": "user", "content": version_diff.diff_to_prompt(d)}],
        )
        text = "".join(b.text for b in msg.content if getattr(b, "type", None) == "text").strip()
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.MULTILINE).strip()
        summary, highlights = "", []
        try:
            data = json.loads(text)
            summary = str(data.get("summary") or data.get("overview") or "").strip()
            highlights = [str(h).strip() for h in (data.get("highlights") or []) if str(h).strip()]
        except json.JSONDecodeError:
            # Salvage a non-JSON response: prose as summary, bullet lines as highlights.
            log.warning("Release-notes prose was not valid JSON; salvaging as text.")
            lines = [l.strip() for l in text.splitlines() if l.strip()]
            bullets = [re.sub(r"^[-*•]\s*", "", l) for l in lines if re.match(r"^[-*•]\s+", l)]
            summary = " ".join(l for l in lines if not re.match(r"^[-*•]\s+", l)) or text
            highlights = bullets
        if not summary:
            summary = fallback["summary"]
        return {"summary": summary, "highlights": highlights, "ai": True}
    except Exception as e:  # noqa: BLE001 — never let prose failure block the PDF
        log.warning("Release-notes prose generation failed (%s: %s); using fallback summary.",
                    type(e).__name__, e)
        return fallback


# --------------------------------------------------------------------------- #
# PDF rendering
# --------------------------------------------------------------------------- #
def _styles() -> dict:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("rnTitle", parent=base["Title"], fontSize=24, leading=28,
                                 textColor=_VIOLET, spaceAfter=2),
        "subtitle": ParagraphStyle("rnSub", parent=base["Heading2"], fontSize=14, leading=18,
                                   textColor=_SLATE, spaceAfter=2),
        "meta": ParagraphStyle("rnMeta", parent=base["Normal"], fontSize=9, textColor=_MUTED,
                               spaceAfter=10),
        "h2": ParagraphStyle("rnH2", parent=base["Heading2"], fontSize=14, leading=18,
                             textColor=_VIOLET, spaceBefore=10, spaceAfter=6),
        "vh": ParagraphStyle("rnVH", parent=base["Heading2"], fontSize=13, leading=16,
                            textColor=colors.HexColor("#1e293b"), spaceBefore=14, spaceAfter=2,
                            borderPadding=(0, 0, 4, 0)),
        "vhmeta": ParagraphStyle("rnVHmeta", parent=base["Normal"], fontSize=8.5, textColor=_MUTED,
                                spaceAfter=6),
        "bugh": ParagraphStyle("rnBugH", parent=base["Heading3"], fontSize=10.5, textColor=_ROSE,
                              spaceBefore=6, spaceAfter=2),
        "enhh": ParagraphStyle("rnEnhH", parent=base["Heading3"], fontSize=10.5, textColor=_EMERALD,
                              spaceBefore=6, spaceAfter=2),
        "body": ParagraphStyle("rnBody", parent=base["Normal"], fontSize=10, leading=14,
                              alignment=TA_LEFT, spaceAfter=4),
        "ticket": ParagraphStyle("rnTicket", parent=base["Normal"], fontSize=9.5, leading=13,
                                leftIndent=10, spaceAfter=1),
    }


def _ticket_line(t: dict, styles: dict):
    from reportlab.platypus import Paragraph
    key = escape(t.get("key", ""))
    summary = escape(t.get("summary", ""))
    status = escape(t.get("status", ""))
    url = t.get("url", "")
    link = f'<a href="{escape(url)}" color="#6d3eff"><b>{key}</b></a>' if url else f"<b>{key}</b>"
    status_txt = f' <font color="#64748b">[{status}]</font>' if status else ""
    return Paragraph(f"{link} &mdash; {summary}{status_txt}", styles["ticket"])


def _draw_chrome(canvas, doc, product: str = "OASYS"):
    """Top rule + footer with page number on every page."""
    canvas.saveState()
    w, h = A4
    canvas.setStrokeColor(_VIOLET)
    canvas.setLineWidth(2)
    canvas.line(20 * mm, h - 14 * mm, w - 20 * mm, h - 14 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(_MUTED)
    canvas.drawString(20 * mm, h - 12.5 * mm, f"SoundHound AI · {product}")
    canvas.drawRightString(w - 20 * mm, 12 * mm, f"Page {doc.page}")
    canvas.drawString(20 * mm, 12 * mm, f"{product} Release Notes")
    canvas.restoreState()


def build_pdf(d: dict, prose: dict, out_path: Path) -> None:
    from reportlab.platypus import (HRFlowable, ListFlowable, ListItem, PageBreak,
                                    Paragraph, SimpleDocTemplate, Spacer)

    styles = _styles()
    src, dst = d["source"], d["destination"]
    generated = datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC")
    # Brand the document by the destination (the release being documented).
    product_name = _product(dst.get("label", "")) or "OASYS"

    story = [
        Paragraph(f"{product_name} Release Notes", styles["title"]),
        Paragraph(f"{escape(_brand(src))} &rarr; {escape(_brand(dst))}", styles["subtitle"]),
        Paragraph(
            f"Generated {generated} &nbsp;·&nbsp; {len(d['range_keys'])} version(s) &nbsp;·&nbsp; "
            f"{d['total_bugs']} bug fixes &nbsp;·&nbsp; {d['total_enhancements']} enhancements",
            styles["meta"],
        ),
        HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#e2e8f0"), spaceAfter=8),
    ]

    # Always render a summary of what changed (AI-written or deterministic).
    summary = prose.get("summary") or prose.get("overview") or ""
    if summary:
        story.append(Paragraph("Summary of Changes", styles["h2"]))
        story.append(Paragraph(escape(summary), styles["body"]))
    if prose.get("highlights"):
        story.append(Paragraph("Key Highlights", styles["h2"]))
        story.append(ListFlowable(
            [ListItem(Paragraph(escape(h), styles["body"]), leftIndent=12) for h in prose["highlights"]],
            bulletColor=_VIOLET, bulletFontSize=8, start="square",
        ))

    story.append(PageBreak())
    story.append(Paragraph("Detailed Changes", styles["h2"]))

    for b in d["buckets"]:
        v = b["version"]
        story.append(Paragraph(escape(_brand(v)), styles["vh"]))
        meta_bits = []
        if v.get("section"):
            meta_bits.append(escape(v["section"]))
        if v.get("release_date"):
            meta_bits.append(f"released {v['release_date']}")
        elif not v.get("released"):
            meta_bits.append("unreleased")
        if meta_bits:
            story.append(Paragraph(" · ".join(meta_bits), styles["vhmeta"]))

        if b.get("error"):
            story.append(Paragraph(f"<i>Could not load tickets: {escape(str(b['error']))}</i>", styles["body"]))
            continue
        if not (b["bugs"] or b["enhancements"] or b["other"]):
            story.append(Paragraph("<i>No bugs or enhancements recorded for this version.</i>", styles["body"]))
            continue

        if b["bugs"]:
            story.append(Paragraph(f"Bug Fixes ({len(b['bugs'])})", styles["bugh"]))
            for t in b["bugs"]:
                story.append(_ticket_line(t, styles))
        if b["enhancements"]:
            story.append(Paragraph(f"Enhancements ({len(b['enhancements'])})", styles["enhh"]))
            for t in b["enhancements"]:
                story.append(_ticket_line(t, styles))
        if b["other"]:
            story.append(Paragraph(f"Other ({len(b['other'])})", styles["bugh"]))
            for t in b["other"]:
                story.append(_ticket_line(t, styles))

    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=18 * mm,
        title=f"{product_name} Release Notes", author=f"SoundHound AI · {product_name}",
    )
    chrome = partial(_draw_chrome, product=product_name)
    doc.build(story, onFirstPage=chrome, onLaterPages=chrome)


# --------------------------------------------------------------------------- #
# Orchestration
# --------------------------------------------------------------------------- #
def _safe(label: str) -> str:
    # Keep spaces/dots/hyphens (valid in filenames); strip only path-illegal chars.
    return re.sub(r'[\\/:*?"<>|]+', "-", (label or "").strip()).strip() or "version"


def create(source_key: str, dest_key: str) -> dict:
    """Generate the PDF and return {file_id, filename, download_path, ...}."""
    d = version_diff.diff(source_key, dest_key)
    prose = _prose(d)

    # Naming convention: "<Source Version> - <Destination Version> - Release Notes"
    # Versions are brand-named (Amelia 7.x / OASYS 1.x) per the house convention.
    filename = f"{_safe(_brand(d['source']))} - {_safe(_brand(d['destination']))} - Release Notes.pdf"

    # Store under a per-id folder using the human filename, so the download
    # served by GET carries the right name (the id keeps URLs opaque + unique).
    file_id = uuid.uuid4().hex[:16]
    out_dir = EXPORTS_DIR / file_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / filename
    build_pdf(d, prose, out_path)
    return {
        "file_id": file_id,
        "filename": filename,
        "download_path": f"/api/diff/release-notes/{file_id}",
        "range_keys": d["range_keys"],
        "total_bugs": d["total_bugs"],
        "total_enhancements": d["total_enhancements"],
        "had_prose": bool(prose.get("ai")),
    }


def path_for(file_id: str) -> Path | None:
    # file_id is our own hex token; still guard against traversal.
    if not re.fullmatch(r"[0-9a-f]{6,32}", file_id or ""):
        return None
    out_dir = EXPORTS_DIR / file_id
    if not out_dir.is_dir():
        return None
    pdfs = sorted(out_dir.glob("*.pdf"))
    return pdfs[0] if pdfs else None
