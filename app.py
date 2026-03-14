"""
app.py
------
Main pipeline for the DDR AI System.
Orchestrates the full workflow:

  Step 1: Extract text from Inspection Report PDF
  Step 2: Extract text from Thermal Report PDF
  Step 3: Extract images from both PDFs
  Step 4: Merge all data into a unified context
  Step 5: Build LLM prompt
  Step 6: Call groq API → generate DDR Markdown
  Step 7: (Optional) Export to HTML
  Step 8: Print summary

Usage:
    python app.py --inspection data/inspection_report.pdf \\
                  --thermal data/thermal_report.pdf \\
                  --output output/

    Or use environment variables / defaults defined below.
"""

import argparse
import logging
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

# Add src/ to path so modules are importable
sys.path.insert(0, str(Path(__file__).parent / "src"))

from extract_text import extract_text_from_pdf, get_document_summary
from extract_images import extract_images_from_pdf, build_image_index, format_image_list_for_prompt
from merge_data import merge_documents, build_llm_prompt
from generate_ddr import generate_ddr_report, generate_html_from_markdown

# ──────────────────────────────────────────────
# Logging configuration
# ──────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger("DDR_AI_System")


def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="DDR AI System – Generate a Detailed Diagnostic Report from inspection PDFs."
    )
    parser.add_argument(
        "--inspection", "-i",
        type=str,
        default=os.environ.get("INSPECTION_PDF", "data/inspection_report.pdf"),
        help="Path to the Inspection Report PDF (default: data/inspection_report.pdf)"
    )
    parser.add_argument(
        "--thermal", "-t",
        type=str,
        default=os.environ.get("THERMAL_PDF", "data/thermal_report.pdf"),
        help="Path to the Thermal Report PDF (default: data/thermal_report.pdf)"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=os.environ.get("OUTPUT_DIR", "output/"),
        help="Output directory for the DDR report and images (default: output/)"
    )
    parser.add_argument(
        "--html",
        action="store_true",
        default=False,
        help="Also generate an HTML version of the DDR report"
    )
    parser.add_argument(
        "--report-name",
        type=str,
        default="ddr_report.md",
        help="Filename for the output DDR report (default: ddr_report.md)"
    )
    return parser.parse_args()


def run_pipeline(
    inspection_pdf: str,
    thermal_pdf: str,
    output_dir: str,
    report_name: str = "ddr_report.md",
    generate_html: bool = False
) -> dict:
    """
    Run the full DDR generation pipeline.

    Args:
        inspection_pdf: Path to the Inspection Report PDF.
        thermal_pdf:    Path to the Thermal Report PDF.
        output_dir:     Directory for all outputs.
        report_name:    Filename for the Markdown DDR report.
        generate_html:  If True, also output an HTML version.

    Returns:
        Dict with paths to generated files and a summary string.
    """
    start_time = time.time()

    output_path = Path(output_dir)
    images_dir = output_path / "images"
    output_path.mkdir(parents=True, exist_ok=True)
    images_dir.mkdir(parents=True, exist_ok=True)

    logger.info("=" * 60)
    logger.info("  DDR AI System – Starting Pipeline")
    logger.info("=" * 60)

    # ── Step 1: Extract text from Inspection Report ──────────────
    logger.info("\n[Step 1/6] Extracting text from Inspection Report...")
    inspection_data = extract_text_from_pdf(inspection_pdf)
    logger.info(f"  {get_document_summary(inspection_data)}")

    # ── Step 2: Extract text from Thermal Report ──────────────────
    logger.info("\n[Step 2/6] Extracting text from Thermal Report...")
    thermal_data = extract_text_from_pdf(thermal_pdf)
    logger.info(f"  {get_document_summary(thermal_data)}")

    # ── Step 3: Extract images from both PDFs ────────────────────
    logger.info("\n[Step 3/6] Extracting images from both reports...")
    inspection_images = extract_images_from_pdf(
        inspection_pdf,
        output_dir=str(images_dir),
        prefix="inspection"
    )
    thermal_images = extract_images_from_pdf(
        thermal_pdf,
        output_dir=str(images_dir),
        prefix="thermal"
    )

    # Build unified image index
    image_index = build_image_index(inspection_images, thermal_images)
    logger.info(f"  {image_index['summary']}")

    # ── Step 4: Merge all data ────────────────────────────────────
    logger.info("\n[Step 4/6] Merging inspection + thermal data...")
    merged_ctx = merge_documents(inspection_data, thermal_data, image_index)
    if merged_ctx.conflict_hints:
        logger.info(f"  Conflict hints detected: {merged_ctx.conflict_hints[:120]}...")

    # ── Step 5: Build LLM prompt ──────────────────────────────────
    logger.info("\n[Step 5/6] Building LLM prompt...")
    prompt = build_llm_prompt(merged_ctx)
    logger.info(f"  Prompt length: {len(prompt)} characters")

    # ── Step 6: Generate DDR via Claude API ───────────────────────
    logger.info("\n[Step 6/6] Calling Claude API to generate DDR report...")
    report_path = generate_ddr_report(
        prompt=prompt,
        image_index=image_index,
        output_dir=str(output_path),
        output_filename=report_name
    )

    result = {
        "markdown_report": report_path,
        "html_report": None,
        "images_dir": str(images_dir),
        "num_images": len(image_index["all_images"]),
        "inspection_pages": len(inspection_data["pages"]),
        "thermal_pages": len(thermal_data["pages"])
    }

    # ── Optional: Generate HTML ───────────────────────────────────
    if generate_html:
        logger.info("\n[Optional] Generating HTML version...")
        html_path = generate_html_from_markdown(report_path)
        result["html_report"] = html_path

    elapsed = time.time() - start_time
    logger.info("\n" + "=" * 60)
    logger.info(f"  ✅ Pipeline complete in {elapsed:.1f}s")
    logger.info(f"  📄 DDR Report: {report_path}")
    if result["html_report"]:
        logger.info(f"  🌐 HTML Report: {result['html_report']}")
    logger.info(f"  🖼️  Images saved: {result['num_images']} in {images_dir}")
    logger.info("=" * 60)

    return result


def main():
    """Entry point when running app.py directly."""
    # Load .env file if present (for ANTHROPIC_API_KEY)
    load_dotenv()

    args = parse_args()

    # Validate input files exist
    for label, path in [("Inspection PDF", args.inspection), ("Thermal PDF", args.thermal)]:
        if not Path(path).exists():
            logger.error(f"{label} not found: {path}")
            logger.error("Please place your PDF files in the data/ folder and try again.")
            sys.exit(1)

    # Check API key
    if not os.environ.get("ANTHROPIC_API_KEY"):
        logger.error("ANTHROPIC_API_KEY is not set.")
        logger.error("Add it to a .env file in the project root: ANTHROPIC_API_KEY=sk-ant-...")
        sys.exit(1)

    # Run the pipeline
    try:
        result = run_pipeline(
            inspection_pdf=args.inspection,
            thermal_pdf=args.thermal,
            output_dir=args.output,
            report_name=args.report_name,
            generate_html=args.html
        )
        print(f"\n✅ Success! DDR report saved to: {result['markdown_report']}")
        sys.exit(0)

    except FileNotFoundError as e:
        logger.error(f"File not found: {e}")
        sys.exit(1)
    except EnvironmentError as e:
        logger.error(str(e))
        sys.exit(1)
    except Exception as e:
        logger.exception(f"Pipeline failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
