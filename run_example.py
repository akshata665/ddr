"""
run_example.py
--------------
Example execution script that generates two minimal sample PDFs
(a mock inspection report and a mock thermal report) and then
runs the full DDR AI pipeline on them.

This lets you test the system without needing real documents.

Usage:
    python run_example.py

Prerequisites:
    - pip install -r requirements.txt
    - GROQ_API_KEY set in .env or environment
"""

import os
import sys
import logging
from pathlib import Path

# ── Ensure the project root is on the path ──────────────────────
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger("run_example")


def create_sample_pdfs():
    """
    Generate minimal sample PDFs using reportlab.
    These simulate what a real inspection + thermal report might contain.
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        )
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import cm
    except ImportError:
        logger.error("reportlab not installed. Run: pip install reportlab")
        sys.exit(1)

    styles = getSampleStyleSheet()
    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)

    # ── Sample Inspection Report ─────────────────────────────────
    inspection_path = data_dir / "inspection_report.pdf"
    doc = SimpleDocTemplate(str(inspection_path), pagesize=A4)
    story = []
    h1 = styles["Heading1"]
    h2 = styles["Heading2"]
    body = styles["Normal"]

    story.append(Paragraph("SITE INSPECTION REPORT", h1))
    story.append(Paragraph("Property: 42 Oakwood Avenue, Building Block C", body))
    story.append(Paragraph("Inspection Date: 10 March 2025", body))
    story.append(Paragraph("Inspector: James Harrington, CEng", body))
    story.append(Spacer(1, 0.5 * cm))

    story.append(Paragraph("1. Executive Overview", h2))
    story.append(Paragraph(
        "A routine structural and water ingress inspection was carried out on the above "
        "property. Multiple defects were identified across three primary zones: the flat roof, "
        "the north-facing external wall, and the basement utility area. Conditions range from "
        "minor to potentially serious and require prompt attention.", body
    ))
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("2. Roof – Flat Roof Section (Zone A)", h2))
    story.append(Paragraph(
        "Significant blistering and cracking was observed across approximately 30% of the "
        "felt membrane surface. Ponding water found in the north-west corner. Flashing detail "
        "around the HVAC unit is partially lifted and unsealed. Standing water depth measured "
        "at 20mm after recent rainfall. Drainage outlet partially blocked with debris.", body
    ))
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("3. North-Facing External Wall (Zone B)", h2))
    story.append(Paragraph(
        "Visible efflorescence (white salt deposits) along the base of the wall up to 0.8m "
        "height. Multiple hairline cracks observed in the render coat, two of which have "
        "widths exceeding 1.5mm (structurally noteworthy). Damp patches visible at the "
        "internal face of the wall in the adjacent corridor. Paint peeling in sections "
        "consistent with prolonged moisture exposure.", body
    ))
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("4. Basement Utility Room (Zone C)", h2))
    story.append(Paragraph(
        "Active water ingress at the base of the eastern wall – estimated seepage rate low "
        "but continuous. Evidence of prior flooding: tide marks at 150mm above floor level. "
        "Mould growth (black) observed on the eastern and northern walls covering an area of "
        "approximately 2 sq m. Electrical consumer unit in close proximity to wet wall – "
        "safety concern flagged. Floor drain appears functional.", body
    ))
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("5. Windows and Doors (Zone D)", h2))
    story.append(Paragraph(
        "Three double-glazed units in the north elevation show failed seals (condensation "
        "between panes). Door frame on ground floor fire exit shows warping consistent with "
        "moisture absorption. Weatherstripping on two external doors is perished.", body
    ))
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("6. Inspector Notes", h2))
    story.append(Paragraph(
        "Access to the loft void was not possible on the day of inspection – a follow-up "
        "visit should be arranged. The south-facing elevation was not inspected due to "
        "scaffolding removal prior to appointment.", body
    ))

    doc.build(story)
    logger.info(f"Created sample inspection PDF: {inspection_path}")

    # ── Sample Thermal Report ─────────────────────────────────────
    thermal_path = data_dir / "thermal_report.pdf"
    doc2 = SimpleDocTemplate(str(thermal_path), pagesize=A4)
    story2 = []

    story2.append(Paragraph("THERMAL IMAGING DIAGNOSTIC REPORT", h1))
    story2.append(Paragraph("Property: 42 Oakwood Avenue, Building Block C", body))
    story2.append(Paragraph("Survey Date: 11 March 2025", body))
    story2.append(Paragraph("Thermographer: Dr. Priya Nair, ITC Level 2", body))
    story2.append(Spacer(1, 0.5 * cm))

    story2.append(Paragraph("1. Survey Conditions", h2))
    story2.append(Paragraph(
        "External ambient temperature: 7°C. Internal temperature: 19°C. "
        "Delta-T (temperature difference): 12°C – sufficient for meaningful thermal analysis. "
        "Relative humidity: 68%. Survey conducted at night to eliminate solar gain interference.", body
    ))
    story2.append(Spacer(1, 0.3 * cm))

    story2.append(Paragraph("2. Flat Roof – Thermal Findings (Zone A)", h2))
    story2.append(Paragraph(
        "Thermal imaging confirms significant moisture saturation in the north-west quadrant "
        "of the flat roof. Peak anomalous temperature recorded: 14.2°C vs dry area baseline "
        "of 8.1°C – a differential of 6.1°C indicating active moisture retention. "
        "Affected area estimated at 12 sq m. The area around the HVAC flashing shows a "
        "linear heat bridge consistent with a breached waterproof membrane.", body
    ))
    story2.append(Spacer(1, 0.3 * cm))

    story2.append(Paragraph("3. North-Facing Wall – Thermal Findings (Zone B)", h2))
    story2.append(Paragraph(
        "Thermal scan of the north wall internal face reveals a cold spot pattern at low level "
        "consistent with moisture ingress through the external render. Temperature at affected "
        "zone: 11.3°C vs dry wall area: 15.8°C. The pattern suggests water is tracking down "
        "from an upper point of entry, likely the window sill junctions. "
        "No significant structural thermal bridging identified beyond the moisture effect.", body
    ))
    story2.append(Spacer(1, 0.3 * cm))

    story2.append(Paragraph("4. Basement (Zone C) – Thermal Findings", h2))
    story2.append(Paragraph(
        "Strong thermal anomaly on the eastern basement wall. Surface temperature: 9.4°C "
        "vs adjacent dry section: 16.1°C. Differential of 6.7°C. Moisture plume extends "
        "approximately 0.6m up from floor level consistent with rising damp combined with "
        "lateral groundwater ingress. Mould colonies visible in optical imagery correspond "
        "exactly with the cold thermal zones. Electrical panel area shows no thermal anomaly "
        "at this time but proximity to wet wall remains a concern.", body
    ))
    story2.append(Spacer(1, 0.3 * cm))

    story2.append(Paragraph("5. Windows (Zone D) – Thermal Findings", h2))
    story2.append(Paragraph(
        "Failed double-glazed sealed units confirmed thermally: surface temperature of inner "
        "pane at failed seal edges averages 9.8°C vs intact unit average of 14.2°C. "
        "Heat loss through failed units is significant. Three units flagged.", body
    ))
    story2.append(Spacer(1, 0.3 * cm))

    story2.append(Paragraph("6. Thermal Survey Summary Table", h2))
    table_data = [
        ["Zone", "Area", "Min Temp (°C)", "Max Temp (°C)", "Anomaly"],
        ["A", "Flat Roof NW", "8.1", "14.2", "Moisture saturation"],
        ["B", "North Wall", "11.3", "15.8", "Water ingress / tracking"],
        ["C", "Basement East Wall", "9.4", "16.1", "Rising/lateral damp + mould"],
        ["D", "Windows (N elevation)", "9.8", "14.2", "Failed sealed units"],
    ]
    tbl = Table(table_data, colWidths=[2*cm, 4*cm, 3.5*cm, 3.5*cm, 5*cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a3a5c")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef3f8")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    story2.append(tbl)
    story2.append(Spacer(1, 0.3 * cm))

    story2.append(Paragraph("7. Thermographer Notes", h2))
    story2.append(Paragraph(
        "Loft area was not surveyed (access not provided). South elevation not covered. "
        "A follow-up survey post-remediation is recommended to verify efficacy of repairs.", body
    ))

    doc2.build(story2)
    logger.info(f"Created sample thermal PDF: {thermal_path}")

    return str(inspection_path), str(thermal_path)


def main():
    logger.info("DDR AI System – Example Run")
    logger.info("Generating sample PDF documents...")

    # Generate sample PDFs
    inspection_pdf, thermal_pdf = create_sample_pdfs()

    # Check API key — now using Groq
    if not os.environ.get("GROQ_API_KEY"):
        logger.error("GROQ_API_KEY not set. Please add it to .env")
        logger.error("Get your free key at: https://console.groq.com")
        sys.exit(1)

    # Run the full pipeline
    from app import run_pipeline

    logger.info("\nRunning DDR pipeline on sample documents...\n")
    result = run_pipeline(
        inspection_pdf=inspection_pdf,
        thermal_pdf=thermal_pdf,
        output_dir="output/",
        report_name="sample_ddr_report.md",
        generate_html=True
    )

    print("\n" + "=" * 50)
    print("✅ Example run complete!")
    print(f"📄 Markdown DDR: {result['markdown_report']}")
    if result.get("html_report"):
        print(f"🌐 HTML DDR:      {result['html_report']}")
    print(f"🖼️  Images:        {result['num_images']} extracted")
    print("=" * 50)


if __name__ == "__main__":
    main()