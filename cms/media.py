"""Storing uploads: the original is kept untouched, smaller web copies are made beside it."""
import io
import uuid
from pathlib import Path

from django.core.files.base import ContentFile
from django.utils.text import slugify
from PIL import Image, ImageOps

from .models import MediaAsset
from .validators import inspect_upload

WEB_WIDTH = 1920
THUMB_WIDTH = 640
HEAVY = 600 * 1024  # originals above this also get a web copy


def _resized(img, width):
    copy = img.copy()
    copy.thumbnail((width, width * 4))
    out = io.BytesIO()
    copy.save(out, "WEBP", quality=85, method=4)
    return ContentFile(out.getvalue())


def create_asset(upload, **fields):
    """Validate an uploaded file and save it as a MediaAsset."""
    kind, width, height = inspect_upload(upload)
    stem = slugify(Path(upload.name).stem)[:60] or "file"
    ext = Path(upload.name).suffix.lower()
    name = f"{stem}-{uuid.uuid4().hex[:8]}"
    if not fields.get("title"):
        fields["title"] = Path(upload.name).stem[:200]
    asset = MediaAsset(kind=kind, width=width, height=height, size=upload.size, **fields)
    asset.file.save(name + ext, upload, save=False)
    if kind == "image":
        upload.seek(0)
        with Image.open(upload) as source:
            img = ImageOps.exif_transpose(source)
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA")
            if width > WEB_WIDTH or upload.size > HEAVY:
                asset.web_file.save(name + ".webp", _resized(img, WEB_WIDTH), save=False)
            if width > THUMB_WIDTH:
                asset.thumb_file.save(name + ".webp", _resized(img, THUMB_WIDTH), save=False)
    asset.save()
    return asset


def delete_asset(asset):
    """Delete the record, then its files. Raises ProtectedError while in use."""
    files = [f for f in (asset.file, asset.web_file, asset.thumb_file) if f]
    asset.delete()
    for f in files:
        f.storage.delete(f.name)
