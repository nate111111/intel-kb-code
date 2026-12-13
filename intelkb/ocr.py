"""OCR and vision adapters. Called only for scanned pages and images inside documents.

Request/response shapes are configurable ([ocr], [vision]) so internal APIs plug in
without code changes.
"""
from __future__ import annotations

import base64
import io
import re

import httpx

from .config import Settings


class OCRUnavailable(RuntimeError):
    pass


def _dig(obj, dotted: str):
    for part in dotted.split(".") if dotted else []:
        if isinstance(obj, dict):
            obj = obj.get(part)
        elif isinstance(obj, list) and part.isdigit():
            obj = obj[int(part)]
        else:
            return None
    return obj


def ocr_file(s: Settings, data: bytes, filename: str) -> list[str]:
    """Return page texts (one entry if the API has no page split)."""
    c = s["ocr"]
    if c.get("mode") != "http":
        raise OCRUnavailable("OCR is disabled ([ocr] mode = none)")
    key = s.secret("ocr.api_key_env")
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    r = httpx.post(c["url"], files={c.get("file_field", "file"): (filename, data)},
                   headers=headers, timeout=600)
    r.raise_for_status()
    js = r.json()
    pages = _dig(js, c.get("pages_path", ""))
    if isinstance(pages, list) and pages:
        k = c.get("page_text_key", "text")
        return [p.get(k, "") if isinstance(p, dict) else str(p) for p in pages]
    return [_dig(js, c.get("text_path", "text")) or ""]


def ocr_pdf_page(s: Settings, pdf_path, page_index: int) -> str:
    from pypdf import PdfReader, PdfWriter

    w = PdfWriter()
    w.add_page(PdfReader(str(pdf_path)).pages[page_index])
    buf = io.BytesIO()
    w.write(buf)
    return "\n".join(ocr_file(s, buf.getvalue(), f"page_{page_index + 1}.pdf"))


VISION_PROMPT = (
    "You are reading one image taken from a business document.\n"
    "1) Under the line 'TEXT:' transcribe every piece of readable text exactly as written, "
    "line by line, in the original language. Write NONE if there is no text.\n"
    "2) Under the line 'DESCRIPTION:' describe in 2-6 sentences what the image shows "
    "(diagram, chart, table, photo): the parts, how they connect, and any values. "
    "Do not guess what is not visible."
)


def describe_image(s: Settings, data: bytes, mime: str = "image/png") -> tuple[str, str]:
    """Return (transcribed_text, description). description is a MODEL DESCRIPTION, not source text."""
    mode = s.get("vision.mode", "off")
    if mode == "ocr_only":
        return "\n".join(ocr_file(s, data, "image" + _ext(mime))), ""
    if mode != "api":
        raise OCRUnavailable("vision is off")
    c = s["vision"]
    key = s.secret("vision.api_key_env")
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    b64 = base64.b64encode(data).decode()
    body = {"model": c["model"], "temperature": 0, "messages": [{"role": "user", "content": [
        {"type": "text", "text": VISION_PROMPT},
        {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}]}]}
    import time as _time
    from . import tracing
    t0 = _time.time()
    try:
        r = httpx.post(c["base_url"].rstrip("/") + "/chat/completions", json=body, headers=headers, timeout=300)
        r.raise_for_status()
        resp = r.json()
        out = resp["choices"][0]["message"]["content"]
    except Exception as e:
        tracing.generation("vision", model=c.get("model"), prompt_version="vision-1",
                           input=f"{VISION_PROMPT}\n[image {mime}, {len(data)} bytes]", start=t0,
                           end=_time.time(), error=f"{type(e).__name__}: {e}")
        raise
    tracing.generation("vision", model=c.get("model"), prompt_version="vision-1",
                       input=f"{VISION_PROMPT}\n[image {mime}, {len(data)} bytes]",
                       output=out, start=t0, end=_time.time(), usage=resp.get("usage"))
    m = re.search(r"TEXT:\s*(.*?)\s*DESCRIPTION:\s*(.*)", out, re.S | re.I)
    if not m:
        return "", out.strip()
    text = m.group(1).strip()
    return ("" if text.upper() == "NONE" else text), m.group(2).strip()


def _ext(mime: str) -> str:
    return {"image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif",
            "image/tiff": ".tif", "image/bmp": ".bmp"}.get(mime, ".png")
