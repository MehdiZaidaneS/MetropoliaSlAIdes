
import fitz


def extract_text_from_pdf(pdf_bytes):

    pages = []

    document = fitz.open(stream=pdf_bytes, filetype="pdf")

    try:
        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text").strip()

            if text:
                pages.append({
                    "page": page_number,
                    "text": text
                })
    finally:
        document.close()

    if not pages:
        raise ValueError(
            "No readable text was found. The PDF may contain scanned images instead of text."
        )

    return pages
