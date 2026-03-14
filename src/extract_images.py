"""
extract_images.py
-----------------
Extracts images embedded inside PDF files using PyMuPDF (fitz).
Saves each image to disk and returns metadata for embedding in the DDR report.
Works for both Inspection Reports and Thermal Reports.
"""

import logging
import hashlib
from pathlib import Path
from typing import Optional

import fitz  # PyMuPDF
from PIL import Image
import io

logger = logging.getLogger(__name__)

# Minimum image dimensions to avoid extracting tiny icons / decorative elements
MIN_WIDTH = 80
MIN_HEIGHT = 80

# Supported image formats to extract
SUPPORTED_FORMATS = {"png", "jpeg", "jpg", "bmp", "tiff", "webp"}


def extract_images_from_pdf(
    pdf_path: str,
    output_dir: str,
    prefix: str = "img"
) -> list[dict]:
    """
    Extract all meaningful images from a PDF file.

    Args:
        pdf_path:   Path to the source PDF file.
        output_dir: Directory where extracted images will be saved.
        prefix:     Filename prefix for saved images (e.g., 'inspection', 'thermal').

    Returns:
        List of image metadata dicts:
            {
                'file_path':  absolute path to saved image,
                'page_num':   PDF page the image was on (1-indexed),
                'index':      image index on that page,
                'width':      image width in pixels,
                'height':     image height in pixels,
                'format':     image format string (e.g., 'png'),
                'source_pdf': source PDF filename,
                'md_tag':     ready-to-use Markdown image tag
            }
    """
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    extracted = []
    seen_hashes = set()  # De-duplicate identical images across pages

    doc = fitz.open(str(path))
    logger.info(f"Scanning {len(doc)} pages in {path.name} for images...")

    for page_num in range(len(doc)):
        page = doc[page_num]

        # Get list of image references on this page
        image_list = page.get_images(full=True)

        for img_index, img_ref in enumerate(image_list):
            xref = img_ref[0]  # The XREF number uniquely identifies the image object

            try:
                # Extract the raw image data from the PDF
                base_image = doc.extract_image(xref)
            except Exception as e:
                logger.warning(f"Could not extract image xref={xref} on page {page_num+1}: {e}")
                continue

            img_bytes = base_image["image"]
            img_format = base_image.get("ext", "png").lower()

            # Skip unsupported or very small images
            if img_format not in SUPPORTED_FORMATS:
                continue

            # Use Pillow to verify dimensions
            try:
                pil_img = Image.open(io.BytesIO(img_bytes))
                width, height = pil_img.size
            except Exception:
                continue

            if width < MIN_WIDTH or height < MIN_HEIGHT:
                logger.debug(f"Skipping small image ({width}x{height}) on page {page_num+1}")
                continue

            # De-duplicate: skip if we've already saved this exact image
            img_hash = hashlib.md5(img_bytes).hexdigest()
            if img_hash in seen_hashes:
                logger.debug(f"Skipping duplicate image on page {page_num+1}")
                continue
            seen_hashes.add(img_hash)

            # Build output filename
            filename = f"{prefix}_page{page_num+1}_img{img_index+1}.{img_format}"
            save_path = out_dir / filename

            # Save the image to disk
            with open(save_path, "wb") as f:
                f.write(img_bytes)

            # Build a relative path for Markdown embedding
            md_tag = f"![{prefix} page {page_num+1} image {img_index+1}]({save_path})"

            meta = {
                "file_path": str(save_path.resolve()),
                "page_num": page_num + 1,
                "index": img_index + 1,
                "width": width,
                "height": height,
                "format": img_format,
                "source_pdf": path.name,
                "md_tag": md_tag,
                "filename": filename
            }
            extracted.append(meta)
            logger.info(f"Saved: {filename} ({width}x{height})")

    doc.close()
    logger.info(f"Total images extracted from {path.name}: {len(extracted)}")
    return extracted


def build_image_index(
    inspection_images: list[dict],
    thermal_images: list[dict]
) -> dict:
    """
    Combine image lists from both documents into a single indexed structure.
    Annotates each image with its document type for later placement in the DDR.

    Args:
        inspection_images: Images from the Inspection Report.
        thermal_images:    Images from the Thermal Report.

    Returns:
        Dict with:
            'all_images': combined list with 'doc_type' added
            'inspection': inspection images only
            'thermal':    thermal images only
            'summary':    short summary string
    """
    for img in inspection_images:
        img["doc_type"] = "inspection"
    for img in thermal_images:
        img["doc_type"] = "thermal"

    all_images = inspection_images + thermal_images

    summary = (
        f"Inspection images: {len(inspection_images)} | "
        f"Thermal images: {len(thermal_images)} | "
        f"Total: {len(all_images)}"
    )

    return {
        "all_images": all_images,
        "inspection": inspection_images,
        "thermal": thermal_images,
        "summary": summary
    }


def format_image_list_for_prompt(images: list[dict]) -> str:
    """
    Create a human-readable list of images for inclusion in the LLM prompt.
    The LLM will use this to reference images by filename when placing them in the DDR.
    """
    if not images:
        return "No images extracted."

    lines = []
    for img in images:
        lines.append(
            f"- [{img['doc_type'].upper()} | Page {img['page_num']}] "
            f"Filename: {img['filename']} | Size: {img['width']}x{img['height']}px"
        )
    return "\n".join(lines)
