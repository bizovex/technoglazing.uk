"""Checks for links and uploaded files."""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from django.core.exceptions import ValidationError
from PIL import Image

MB = 1024 * 1024
MAX_IMAGE = 10 * MB
MAX_VIDEO = 50 * MB
MAX_SVG = 500 * 1024
MAX_PIXELS = 40_000_000
RASTER = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}
VIDEO = {".mp4", ".webm"}

SVG_TAGS = {"svg", "g", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "text", "tspan",
            "title", "desc", "defs", "lineargradient", "radialgradient", "stop", "clippath", "mask", "use"}
LINK = re.compile(r"^(#[\w-]*|/(?![/\\])\S*|https?://\S+|mailto:\S+|tel:[+\d\s()-]+)$", re.I)


def validate_link(value):
    """Only in-page, same-site, web, mail and phone links: never javascript: or data:."""
    if value and not LINK.match(value):
        raise ValidationError("Enter #section, /path/, https://…, mailto:… or tel:…")


def _check_svg(data):
    """Accept plain vector drawings only; anything that could run or fetch is refused."""
    lowered = data.lower()
    if b"<!doctype" in lowered or b"<!entity" in lowered or b"<?xml-stylesheet" in lowered:
        raise ValidationError("This SVG has a document type or stylesheet, which is not allowed.")
    try:
        root = ET.fromstring(data.decode("utf-8-sig"))
    except (ET.ParseError, UnicodeDecodeError):
        raise ValidationError("This is not a readable SVG file.")
    if root.tag.rsplit("}", 1)[-1] != "svg":
        raise ValidationError("This is not an SVG file.")
    for el in root.iter():
        tag = el.tag.rsplit("}", 1)[-1].lower()
        if tag not in SVG_TAGS:
            raise ValidationError(f"SVG element <{tag}> is not allowed.")
        for name, value in el.attrib.items():
            name = name.rsplit("}", 1)[-1].lower()
            value = value.strip().lower()
            if name.startswith("on"):
                raise ValidationError("SVG files with scripts are not allowed.")
            if name == "href" and not value.startswith("#"):
                raise ValidationError("SVG files may not link to other files.")
            if "javascript:" in value or "@import" in value or "\\" in value or \
                    re.search(r"url\(\s*['\"]?(?!#)", value):
                raise ValidationError("SVG files may not load other resources.")


def inspect_upload(upload):
    """Return (kind, width, height) or raise ValidationError."""
    ext = Path(upload.name).suffix.lower()
    upload.seek(0)
    try:
        if ext in RASTER:
            if upload.size > MAX_IMAGE:
                raise ValidationError("Images must be 10 MB or smaller.")
            try:
                with Image.open(upload) as img:
                    if img.format != RASTER[ext]:
                        raise ValidationError("The file's contents do not match its extension.")
                    width, height = img.size
                    if width * height > MAX_PIXELS:
                        raise ValidationError("The picture is larger than 40 megapixels.")
                    img.verify()
            except ValidationError:
                raise
            except Exception:
                raise ValidationError("This file is not a valid image.")
            return "image", width, height
        if ext == ".svg":
            if upload.size > MAX_SVG:
                raise ValidationError("SVG files must be 500 KB or smaller.")
            _check_svg(upload.read())
            return "svg", 0, 0
        if ext in VIDEO:
            if upload.size > MAX_VIDEO:
                raise ValidationError("Videos must be 50 MB or smaller.")
            head = upload.read(12)
            good = head[4:8] == b"ftyp" if ext == ".mp4" else head[:4] == b"\x1a\x45\xdf\xa3"
            if not good:
                raise ValidationError("This file is not a valid video.")
            return "video", 0, 0
        raise ValidationError("Allowed file types: JPG, PNG, WebP, SVG, MP4 and WebM.")
    finally:
        upload.seek(0)
