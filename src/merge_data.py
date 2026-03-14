"""
merge_data.py
-------------
Merges extracted text and image metadata from the Inspection Report
and the Thermal Report into a unified context object.

This module also performs lightweight pre-processing:
  - Labels each document's content clearly
  - Flags potential conflicts (temperature readings in both docs, etc.)
  - Summarises available images by page

The merged context is then passed to the LLM for DDR generation.
"""

import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class MergedContext:
    """
    Holds all extracted data ready to be fed into the LLM prompt.
    """
    # Full text from each document
    inspection_text: str = ""
    thermal_text: str = ""

    # Page-level text breakdowns (list of {page_num, text})
    inspection_pages: list = field(default_factory=list)
    thermal_pages: list = field(default_factory=list)

    # Image metadata lists
    inspection_images: list = field(default_factory=list)
    thermal_images: list = field(default_factory=list)
    all_images: list = field(default_factory=list)

    # Pre-computed helper strings for the LLM prompt
    image_list_str: str = ""
    conflict_hints: str = ""

    # Source file names
    inspection_source: str = "Inspection Report"
    thermal_source: str = "Thermal Report"


def merge_documents(
    inspection_extraction: dict,
    thermal_extraction: dict,
    image_index: dict
) -> MergedContext:
    """
    Merge text and image data from both documents into a single MergedContext.

    Args:
        inspection_extraction: Output of extract_text_from_pdf() for inspection PDF.
        thermal_extraction:    Output of extract_text_from_pdf() for thermal PDF.
        image_index:           Output of build_image_index() combining both image lists.

    Returns:
        A populated MergedContext object.
    """
    ctx = MergedContext()

    # ---- Text data ----
    ctx.inspection_text = inspection_extraction.get("full_text", "").strip()
    ctx.thermal_text = thermal_extraction.get("full_text", "").strip()
    ctx.inspection_pages = inspection_extraction.get("pages", [])
    ctx.thermal_pages = thermal_extraction.get("pages", [])
    ctx.inspection_source = inspection_extraction.get("source", "Inspection Report")
    ctx.thermal_source = thermal_extraction.get("source", "Thermal Report")

    # ---- Image data ----
    ctx.inspection_images = image_index.get("inspection", [])
    ctx.thermal_images = image_index.get("thermal", [])
    ctx.all_images = image_index.get("all_images", [])

    # Build image list string for the LLM
    ctx.image_list_str = _build_image_list_string(ctx.all_images)

    # Detect potential conflicts or overlaps between the two documents
    ctx.conflict_hints = _detect_conflicts(ctx.inspection_text, ctx.thermal_text)

    logger.info(
        f"Merged context: {len(ctx.inspection_pages)} inspection pages, "
        f"{len(ctx.thermal_pages)} thermal pages, "
        f"{len(ctx.all_images)} total images"
    )
    return ctx


def build_llm_prompt(ctx: MergedContext) -> str:
    """
    Build the full prompt string to be sent to the LLM.
    This prompt instructs the model to produce a structured DDR report
    in Markdown format, embedding images by filename.

    Args:
        ctx: The merged context from both documents.

    Returns:
        A complete prompt string ready for the Claude API.
    """
    inspection_block = (
        f"=== INSPECTION REPORT ({ctx.inspection_source}) ===\n\n"
        + (ctx.inspection_text if ctx.inspection_text else "[No text extracted - document may be image-based]")
    )

    thermal_block = (
        f"=== THERMAL REPORT ({ctx.thermal_source}) ===\n\n"
        + (ctx.thermal_text if ctx.thermal_text else "[No text extracted - document may be image-based]")
    )

    image_section = (
        "=== EXTRACTED IMAGES (available for embedding) ===\n"
        "Use the filenames below to embed images into the DDR using Markdown syntax:\n"
        "![description](output/images/FILENAME)\n\n"
        + ctx.image_list_str
    )

    conflict_section = ""
    if ctx.conflict_hints:
        conflict_section = (
            "\n=== POTENTIAL CONFLICTS / OVERLAPS DETECTED ===\n"
            + ctx.conflict_hints
            + "\n"
        )

    prompt = f"""You are a senior property diagnostic engineer producing a professional Detailed Diagnostic Report (DDR) for a client.

You have been given:
1. An Inspection Report with site observations.
2. A Thermal Report with temperature readings and thermal imaging findings.
3. A list of extracted images from both documents.

Your task: Read both reports carefully, then generate a complete DDR in Markdown format.

STRICT RULES:
- Do NOT invent any facts not present in the documents.
- If information is missing → write exactly: **Not Available**
- If two sources say conflicting things → explicitly mention the conflict.
- Avoid repeating the same observation twice.
- Use simple, client-friendly language. Avoid excessive jargon.
- Embed images using Markdown syntax where relevant (see image list).
- If an expected image is not in the list → write: *[Image Not Available]*
- Work logically: match thermal findings to the inspection area they relate to.

---

{inspection_block}

---

{thermal_block}

---

{image_section}
{conflict_section}

---

Now generate the complete DDR in the EXACT following structure (use Markdown headers):

# Detailed Diagnostic Report (DDR)

## 1. Property Issue Summary
[Concise 3-5 sentence executive summary of all major issues found across both documents. Mention number of areas affected and severity overview.]

## 2. Area-wise Observations
[For each distinct area/location mentioned in either report, create a subsection:]

### 2.1 [Area Name]
**Inspection Findings:** [What the inspector observed]
**Thermal Findings:** [What the thermal report shows for this area]
**Images:**
[Embed relevant images here using Markdown. If no image available: *[Image Not Available]*]

[Repeat for each area...]

## 3. Probable Root Cause
[For each major issue, state the most likely root cause based on evidence from both documents. Use bullet points. Clearly separate causes per issue type.]

## 4. Severity Assessment
[Create a table or structured list rating each issue:]
| Area | Issue | Severity | Reasoning |
|------|-------|----------|-----------|
[Fill in each row. Severity levels: Critical / High / Medium / Low]

## 5. Recommended Actions
[Prioritised list of recommended actions. Format as:]
**Priority 1 (Immediate):** ...
**Priority 2 (Short-term):** ...
**Priority 3 (Long-term):** ...

## 6. Additional Notes
[Any other relevant observations, caveats, or professional notes not covered above.]

## 7. Missing or Unclear Information
[List everything that was expected but not found, or was ambiguous across documents. Use "Not Available" where applicable.]

---
*Report generated by DDR AI System | Sources: {ctx.inspection_source}, {ctx.thermal_source}*
"""
    return prompt


def _build_image_list_string(images: list) -> str:
    """Format the image list for the LLM prompt."""
    if not images:
        return "No images were extracted from the provided documents.\n"

    lines = []
    for img in images:
        doc_type = img.get("doc_type", "unknown").upper()
        page = img.get("page_num", "?")
        filename = img.get("filename", "unknown")
        w = img.get("width", "?")
        h = img.get("height", "?")
        lines.append(f"- [{doc_type} | Page {page}] {filename} ({w}x{h}px)")

    return "\n".join(lines) + "\n"


def _detect_conflicts(inspection_text: str, thermal_text: str) -> str:
    """
    Simple heuristic to flag potential overlapping or conflicting content
    between the two documents, so the LLM can be made aware.

    Currently checks for:
    - Temperature mentions in both docs
    - Area names mentioned in both docs
    """
    hints = []

    # Check if both documents mention temperature
    temp_keywords = ["°c", "°f", "temperature", "degrees", "thermal", "heat", "cold"]
    insp_has_temp = any(kw in inspection_text.lower() for kw in temp_keywords)
    therm_has_temp = any(kw in thermal_text.lower() for kw in temp_keywords)

    if insp_has_temp and therm_has_temp:
        hints.append(
            "Both documents contain temperature/thermal references. "
            "Check for conflicting readings and reconcile carefully."
        )

    # Look for common area keywords appearing in both
    area_keywords = [
        "roof", "ceiling", "wall", "floor", "basement", "attic",
        "bathroom", "kitchen", "bedroom", "living room", "corridor",
        "facade", "balcony", "window", "door", "pipe", "electrical"
    ]
    shared_areas = [
        kw for kw in area_keywords
        if kw in inspection_text.lower() and kw in thermal_text.lower()
    ]
    if shared_areas:
        hints.append(
            f"Both documents reference these areas: {', '.join(shared_areas)}. "
            "Ensure observations are merged (not duplicated) and conflicts noted."
        )

    return "\n".join(hints)
