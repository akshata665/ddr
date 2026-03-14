"""
generate_ddr.py
---------------
Calls the Groq API (llama-3.3-70b-versatile) to generate the full
Detailed Diagnostic Report (DDR) in Markdown format.

Handles:
  - API call with retry logic
  - Response parsing and cleanup
  - Post-processing: replacing image filenames with actual Markdown tags
  - Saving the final Markdown report to disk
"""

import logging
import os
import re
import time
from pathlib import Path
from typing import Optional

from groq import Groq
import groq as groq_module

logger = logging.getLogger(__name__)

# The model to use (free Groq model - fast and high quality)
MODEL = "llama-3.3-70b-versatile"

# Max tokens for the DDR output (large reports need more room)
MAX_TOKENS = 8192

# Number of retries on API errors
MAX_RETRIES = 3
RETRY_DELAY = 5  # seconds


def generate_ddr_report(
    prompt: str,
    image_index: dict,
    output_dir: str,
    output_filename: str = "ddr_report.md"
) -> str:
    """
    Send the merged prompt to Groq and retrieve the generated DDR report.

    Args:
        prompt:          The full merged prompt (from merge_data.build_llm_prompt).
        image_index:     Dict from build_image_index() with image metadata.
        output_dir:      Directory where the report will be saved.
        output_filename: Name for the output Markdown file.

    Returns:
        Path to the saved Markdown report.
    """
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GROQ_API_KEY environment variable is not set. "
            "Add it to your .env file: GROQ_API_KEY=your-key-here"
        )

    client = Groq(api_key=api_key)

    logger.info(f"Sending prompt to Groq ({MODEL})... [{len(prompt)} chars]")

    raw_response = _call_groq_with_retry(client, prompt)

    logger.info("Received response from Groq. Post-processing...")

    # Replace image filename references with correct relative Markdown paths
    final_markdown = _postprocess_image_paths(raw_response, image_index, output_dir)

    # Save the report
    out_path = Path(output_dir) / output_filename
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(final_markdown)

    logger.info(f"DDR report saved to: {out_path}")
    return str(out_path)


def _call_groq_with_retry(client: Groq, prompt: str) -> str:
    """
    Call the Groq API with automatic retry on transient errors.

    Args:
        client: Instantiated Groq client.
        prompt: The user prompt to send.

    Returns:
        The raw text response from Groq.
    """
    system_prompt = (
        "You are a senior property diagnostic engineer. "
        "You produce precise, client-friendly Detailed Diagnostic Reports (DDR) "
        "in Markdown format. You never invent facts. You clearly label missing "
        "information as 'Not Available' and flag conflicts explicitly. "
        "You embed images using standard Markdown image syntax."
    )

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ]
            )

            # Extract text content from the response
            return response.choices[0].message.content

        except groq_module.RateLimitError as e:
            logger.warning(f"Rate limit hit (attempt {attempt}/{MAX_RETRIES}): {e}")
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY * attempt)
            else:
                raise

        except groq_module.APIStatusError as e:
            logger.error(f"API error (attempt {attempt}/{MAX_RETRIES}): {e}")
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY)
            else:
                raise

        except Exception as e:
            logger.error(f"Unexpected error calling Groq API: {e}")
            raise


def _postprocess_image_paths(
    markdown_text: str,
    image_index: dict,
    output_dir: str
) -> str:
    """
    After the LLM generates the report, ensure all image references use
    correct file paths relative to the output directory.

    The LLM may reference image filenames in several ways:
      - output/images/inspection_page1_img1.png
      - inspection_page1_img1.png
      - ./output/images/inspection_page1_img1.png

    This function normalises all of them to use the actual saved path.

    Args:
        markdown_text: Raw Markdown from the LLM.
        image_index:   Dict containing 'all_images' list with file_path and filename.
        output_dir:    The base output directory for the report.

    Returns:
        Cleaned Markdown with correct image paths.
    """
    all_images = image_index.get("all_images", [])

    # Build a lookup: filename -> actual saved path
    filename_to_path = {}
    for img in all_images:
        filename = img.get("filename", "")
        file_path = img.get("file_path", "")
        if filename and file_path:
            filename_to_path[filename] = file_path

    if not filename_to_path:
        return markdown_text

    result = markdown_text

    # For each known filename, fix any malformed path reference in the Markdown
    for filename, actual_path in filename_to_path.items():
        # Match patterns like: (some/path/filename.ext) or (filename.ext)
        # Replace with the actual absolute path
        pattern = r'\(([^)]*' + re.escape(filename) + r'[^)]*)\)'
        replacement = f'({actual_path})'
        result = re.sub(pattern, replacement, result)

    return result


def generate_html_from_markdown(markdown_path: str) -> str:
    """
    Optional: Convert the Markdown DDR to a styled HTML file for browser viewing.

    Args:
        markdown_path: Path to the saved .md file.

    Returns:
        Path to the generated .html file.
    """
    try:
        import markdown as md_lib
    except ImportError:
        logger.warning("markdown library not installed. Skipping HTML export.")
        return ""

    md_path = Path(markdown_path)
    html_path = md_path.with_suffix(".html")

    with open(md_path, "r", encoding="utf-8") as f:
        md_content = f.read()

    # Convert to HTML with table and fenced code support
    html_body = md_lib.markdown(
        md_content,
        extensions=["tables", "fenced_code", "nl2br"]
    )

    # Wrap in a minimal styled HTML page
    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Detailed Diagnostic Report</title>
    <style>
        body {{
            font-family: 'Segoe UI', Arial, sans-serif;
            max-width: 1000px;
            margin: 40px auto;
            padding: 20px;
            color: #222;
            line-height: 1.7;
        }}
        h1 {{ color: #1a3a5c; border-bottom: 3px solid #1a3a5c; padding-bottom: 10px; }}
        h2 {{ color: #2c5f8a; border-bottom: 1px solid #ccc; padding-bottom: 6px; }}
        h3 {{ color: #3a7abf; }}
        table {{ border-collapse: collapse; width: 100%; margin: 16px 0; }}
        th {{ background: #1a3a5c; color: white; padding: 10px; }}
        td {{ border: 1px solid #ccc; padding: 8px; }}
        tr:nth-child(even) {{ background: #f5f8fc; }}
        img {{ max-width: 100%; border: 1px solid #ddd; border-radius: 4px; margin: 10px 0; }}
        blockquote {{ background: #f0f4f8; border-left: 4px solid #2c5f8a; padding: 10px 20px; }}
        code {{ background: #f4f4f4; padding: 2px 6px; border-radius: 3px; }}
        .footer {{ color: #888; font-size: 0.85em; margin-top: 40px; border-top: 1px solid #eee; padding-top: 10px; }}
    </style>
</head>
<body>
{html_body}
</body>
</html>"""

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(full_html)

    logger.info(f"HTML report saved to: {html_path}")
    return str(html_path)