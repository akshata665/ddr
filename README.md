# DDR AI System
### Detailed Diagnostic Report Generator – Applied AI Builder Assignment

> An end-to-end AI pipeline that reads raw site inspection and thermal imaging documents and generates a structured, client-ready Detailed Diagnostic Report (DDR) using Claude (Anthropic).

---

## What It Does

Given two PDF documents:
- **Inspection Report** – site observations, visual defects, structural notes
- **Thermal Report** – temperature readings, thermal imaging findings

The system:
1. Extracts all text (including tables) from both PDFs
2. Extracts embedded images from both PDFs
3. Merges findings intelligently – avoiding duplication, flagging conflicts
4. Calls the Claude API to generate a structured DDR in Markdown
5. Embeds extracted images into the correct sections of the report
6. Exports an optional styled HTML version

---

## Project Structure

```
DDR_AI_System/
├── app.py                  # Main pipeline orchestrator
├── run_example.py          # Demo script with synthetic PDFs
├── requirements.txt        # Python dependencies
├── .env.example            # API key template
├── README.md               # This file
│
├── data/                   # Place your input PDFs here
│   ├── inspection_report.pdf
│   └── thermal_report.pdf
│
├── src/                    # Core modules
│   ├── __init__.py
│   ├── extract_text.py     # PDF text extraction (pdfplumber + PyMuPDF)
│   ├── extract_images.py   # Image extraction (PyMuPDF)
│   ├── merge_data.py       # Data merging + LLM prompt building
│   └── generate_ddr.py     # Claude API call + Markdown output
│
└── output/                 # Generated reports and images
    ├── ddr_report.md
    ├── ddr_report.html     # (if --html flag used)
    └── images/
        ├── inspection_page1_img1.png
        └── thermal_page2_img1.png
```

---

## Setup

### 1. Clone / Download the Project

```bash
cd DDR_AI_System/
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate           # Windows
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Your API Key

```bash
cp .env.example .env
# Edit .env and add your Anthropic API key:
# ANTHROPIC_API_KEY=sk-ant-your-key-here
```

Get your key at: https://console.anthropic.com

---

## Usage

### Option A – Run with Your Own PDFs

Place your documents in the `data/` folder:
```
data/inspection_report.pdf
data/thermal_report.pdf
```

Then run:
```bash
python app.py
```

With custom paths:
```bash
python app.py \
  --inspection data/my_inspection.pdf \
  --thermal data/my_thermal.pdf \
  --output output/ \
  --html
```

### Option B – Run the Example (No PDFs Required)

This generates synthetic sample PDFs and runs the full pipeline:
```bash
python run_example.py
```

---

## CLI Arguments

| Argument | Default | Description |
|---|---|---|
| `--inspection` | `data/inspection_report.pdf` | Path to Inspection Report PDF |
| `--thermal` | `data/thermal_report.pdf` | Path to Thermal Report PDF |
| `--output` | `output/` | Output directory for reports and images |
| `--html` | Off | Also generate an HTML version |
| `--report-name` | `ddr_report.md` | Output filename for the DDR |

---

## Output: DDR Structure

The generated report always includes:

| Section | Contents |
|---|---|
| **1. Property Issue Summary** | Executive overview of all findings |
| **2. Area-wise Observations** | Per-zone inspection + thermal findings with images |
| **3. Probable Root Cause** | Evidence-based cause analysis per issue |
| **4. Severity Assessment** | Table: Area / Issue / Severity / Reasoning |
| **5. Recommended Actions** | Prioritised action list (Immediate / Short / Long term) |
| **6. Additional Notes** | Professional caveats and extras |
| **7. Missing or Unclear Information** | Explicit "Not Available" entries |

---

## Architecture

```
┌─────────────────────────────────────────┐
│              app.py (Pipeline)          │
└────────────────┬────────────────────────┘
                 │
      ┌──────────┼──────────┐
      ▼          ▼          ▼
 extract_text  extract_images  (both PDFs)
      │          │
      └────┬─────┘
           ▼
      merge_data.py
      (merge + build LLM prompt)
           │
           ▼
      generate_ddr.py
      (Claude API call)
           │
           ▼
      output/ddr_report.md  (+.html)
```

### Module Responsibilities

**`extract_text.py`**
- Uses `pdfplumber` for rich text + table extraction
- Falls back to `PyMuPDF` if pdfplumber fails
- Returns per-page text breakdown

**`extract_images.py`**
- Uses `PyMuPDF` to extract embedded images
- Filters out tiny/decorative images (< 80x80px)
- De-duplicates identical images across pages
- Returns image metadata with Markdown tags

**`merge_data.py`**
- Combines text and images into a `MergedContext` dataclass
- Detects potential conflicts between documents
- Builds the full structured LLM prompt

**`generate_ddr.py`**
- Calls `claude-sonnet-4-20250514` via the Anthropic SDK
- Implements retry logic for API errors
- Post-processes image path references
- Optionally exports to styled HTML

---

## Design Decisions

**Why Claude (Sonnet)?**
Claude excels at structured document analysis, conflict detection, and producing well-formatted Markdown. Its large context window handles long inspection documents reliably.

**Why pdfplumber + PyMuPDF?**
pdfplumber is better at table extraction and text layout. PyMuPDF is better at image extraction and serves as a reliable fallback for text. Using both gives the best coverage.

**Why Markdown output?**
Markdown is portable, embeds images natively, converts trivially to HTML/PDF, and is easy for reviewers to read in GitHub, Notion, or any Markdown viewer.

---

## Limitations & Improvements

**Current Limitations:**
- Scanned/image-only PDFs will have poor text extraction (no OCR built in)
- Image-to-section matching is done by the LLM heuristically (not pixel-exact)
- No web UI (CLI only)

**Planned Improvements:**
- Add Tesseract OCR for scanned PDFs
- Add a Streamlit/Gradio web interface for drag-and-drop uploads
- Use Claude's vision capability to analyse thermal images directly
- Add confidence scoring for severity assessments
- Export to styled PDF via WeasyPrint or ReportLab

---

## Dependencies

| Library | Purpose |
|---|---|
| `anthropic` | Claude API client |
| `pymupdf` | Image extraction + fallback text |
| `pdfplumber` | Primary text + table extraction |
| `pypdf` | PDF utilities |
| `Pillow` | Image validation and processing |
| `python-dotenv` | .env file loading |
| `jinja2` | (available for HTML templating) |
| `markdown` | Markdown → HTML conversion |

---

## License

MIT – Free to use and adapt.

---

*Built for the Applied AI Builder assignment. Uses claude-sonnet-4-20250514 via the Anthropic API.*
