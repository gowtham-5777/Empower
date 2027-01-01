from abc import ABC, abstractmethod
from io import BytesIO
from pathlib import Path
from uuid import uuid4
import re
import httpx
from fastapi import HTTPException
from PIL import Image, ImageFilter, ImageOps, ImageStat
from sqlalchemy import select
from app.models import VerificationDocumentBlob as Blob
from app.core.config import get_settings

LIMIT = 5 * 1024**2
MIME = {
    "webp": "image/webp",
    "pdf": "application/pdf",
    "jpg": "image/jpeg",
    "png": "image/png",
}


class UnreadableImage(HTTPException):
    def __init__(self):
        super().__init__(400, "Unreadable image. Upload a fresh photo.")


def validate_and_optimize_upload(file_bytes, filename, content_type):
    if not 0 < len(file_bytes) <= LIMIT or content_type not in MIME.values():
        raise HTTPException(
            400, "Choose a non-empty JPEG, PNG, WebP or PDF up to 5 MB."
        )
    if content_type == "application/pdf":
        if not file_bytes.startswith(b"%PDF-") or not file_bytes.rstrip().endswith(
            b"%%EOF"
        ):
            raise HTTPException(400, "Invalid PDF.")
        return file_bytes, "pdf", {"pdf": True}
    try:
        with Image.open(BytesIO(file_bytes), formats=["JPEG", "PNG", "WEBP"]) as src:
            if (
                Image.MIME[src.format] != content_type
                or src.width * src.height > 20000000
                or getattr(src, "is_animated", False)
            ):
                raise HTTPException(
                    400,
                    "Use a single image with matching MIME type up to 20 megapixels.",
                )
            src.verify()
        with Image.open(BytesIO(file_bytes)) as src:
            img = ImageOps.exif_transpose(src).convert("RGB")
        img.info.clear()
        w, h = img.size
        if w < 320 or h < 200:
            raise HTTPException(400, "Minimum image size is 320 × 200.")
        gray = img.convert("L")
        brightness = round(ImageStat.Stat(gray).mean[0], 2)
        sharpness = round(
            ImageStat.Stat(
                gray.filter(ImageFilter.FIND_EDGES).crop((1, 1, w - 1, h - 1))
            ).var[0],
            2,
        )
        metrics = dict(width=w, height=h, brightness=brightness, sharpness=sharpness)
        img.thumbnail((2048, 2048))
        for quality in (85, 65, 45, 25):
            stream = BytesIO()
            img.save(stream, "WEBP", quality=quality)
            if stream.tell() <= 800 * 1024:
                return stream.getvalue(), "webp", metrics
        raise HTTPException(400, "Please resize your image.")
    except (Image.DecompressionBombError, OSError, ValueError, SyntaxError, KeyError):
        raise UnreadableImage() from None


class StorageAdapter(ABC):
    @abstractmethod
    def save(self, data, ext, filename): ...
    @abstractmethod
    def read(self, key): ...
    @abstractmethod
    def delete(self, key): ...


class DatabaseBlobStorageAdapter(StorageAdapter):
    def __init__(self, db):
        self.db = db

    def save(self, data, ext, filename):
        key = uuid4().hex + "." + ext
        name = re.sub(r"[^a-zA-Z._-]", "_", Path(filename or "proof").name)[:255]
        self.db.add(
            Blob(
                storage_key=key,
                content_type=MIME[ext],
                byte_size=len(data),
                original_filename=name,
                data=data,
            )
        )
        return key

    def lookup(self, key):
        row = self.db.scalar(select(Blob).filter_by(storage_key=key))
        if not row:
            raise HTTPException(404, "Proof unavailable")
        return row

    def read(self, key):
        return self.lookup(key).data

    def delete(self, key):
        self.db.delete(self.lookup(key))


class LocalPrivateStorageAdapter(StorageAdapter):
    def path(self, key):
        root = get_settings().upload_dir.resolve()
        path = (root / key).resolve()
        if path.parent != root:
            raise HTTPException(404, "Proof unavailable")
        return path

    def save(self, data, ext, filename):
        key = uuid4().hex + "." + ext
        path = self.path(key)
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        path.write_bytes(data)
        return key

    def read(self, key):
        try:
            return self.path(key).read_bytes()
        except FileNotFoundError:
            raise HTTPException(404, "Proof unavailable")

    def delete(self, key):
        self.path(key).unlink(missing_ok=True)


class CloudinaryStorageAdapter(StorageAdapter):
    def __init__(self):
        s = get_settings()
        self.options = dict(
            cloud_name=s.cloudinary_cloud_name,
            api_key=s.cloudinary_api_key,
            api_secret=s.cloudinary_api_secret.get_secret_value(),
            resource_type="raw",
            type="authenticated",
        )
        if not all(self.options.values()):
            raise HTTPException(
                503, "Configure Cloudinary cloud name, API key and secret."
            )

    def save(self, data, ext, filename):
        from cloudinary.uploader import upload

        key = uuid4().hex + "." + ext
        upload(BytesIO(data), public_id=key, overwrite=False, **self.options)
        return key

    def read(self, key):
        from cloudinary.utils import cloudinary_url

        url, _ = cloudinary_url(key, secure=True, sign_url=True, **self.options)
        response = httpx.get(url, timeout=15)
        if response.status_code != 200:
            raise HTTPException(502, "Private proof unavailable")
        return response.content

    def delete(self, key):
        from cloudinary.uploader import destroy

        destroy(key, **self.options)


def storage(db, backend):
    if backend == "db":
        return DatabaseBlobStorageAdapter(db)
    if backend == "local":
        return LocalPrivateStorageAdapter()
    if backend == "cloudinary":
        return CloudinaryStorageAdapter()
    raise HTTPException(503, "Unknown storage backend")
