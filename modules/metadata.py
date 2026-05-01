"""Metadata Analysis module.

Examines EXIF and other metadata embedded in image files.  Manipulated images
often carry tell-tale signs in their metadata — e.g. mismatched software tags,
stripped GPS data, or inconsistent timestamps.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from PIL import Image
from PIL.ExifTags import TAGS


@dataclass
class MetadataResult:
    """Container for metadata analysis results."""

    metadata: dict[str, str]
    warnings: list[str] = field(default_factory=list)
    is_suspicious: bool = False
    description: str = ""


# Software names commonly associated with image editors
_EDITOR_SOFTWARE = [
    "photoshop",
    "gimp",
    "lightroom",
    "affinity",
    "paint.net",
    "pixlr",
    "canva",
    "snapseed",
    "adobe",
    "corel",
    "capture one",
    "darktable",
    "rawtherapee",
    "luminar",
    "fotor",
    "befunky",
    "picmonkey",
]


class MetadataAnalysis:
    """Analyse image metadata for signs of manipulation."""

    def analyze(self, image_path: str) -> MetadataResult:
        warnings: list[str] = []
        metadata: dict[str, str] = {}

        # Basic file info
        file_size = os.path.getsize(image_path)
        metadata["Ukuran File"] = f"{file_size / 1024:.1f} KB"
        metadata["Format File"] = os.path.splitext(image_path)[1].upper().lstrip(".")

        try:
            img = Image.open(image_path)
        except Exception as exc:
            return MetadataResult(
                metadata=metadata,
                warnings=[f"Gagal membuka gambar: {exc}"],
                is_suspicious=False,
                description="Tidak dapat menganalisis metadata gambar.",
            )

        metadata["Resolusi"] = f"{img.width} × {img.height}"
        metadata["Mode Warna"] = str(img.mode)

        exif_data = img.getexif()
        if not exif_data:
            warnings.append(
                "Tidak ada data EXIF. Ini bisa berarti metadata telah dihapus "
                "(umum setelah pengeditan atau upload ke media sosial)."
            )
        else:
            for tag_id, value in exif_data.items():
                tag_name = TAGS.get(tag_id, str(tag_id))
                str_value = str(value)[:200]
                metadata[tag_name] = str_value

            # Check for editing software
            software = metadata.get("Software", "").lower()
            processing = metadata.get("ProcessingSoftware", "").lower()
            for editor in _EDITOR_SOFTWARE:
                if editor in software or editor in processing:
                    warnings.append(
                        f"Gambar diproses dengan software editing: "
                        f"{metadata.get('Software', metadata.get('ProcessingSoftware', 'N/A'))}"
                    )
                    break

            # Check for suspicious thumbnail mismatch
            if hasattr(img, "info") and "thumbnail" in img.info:
                warnings.append(
                    "Thumbnail tertanam ditemukan — thumbnail bisa tidak cocok "
                    "dengan gambar utama setelah manipulasi."
                )

            # Check date/time consistency
            dt_original = metadata.get("DateTimeOriginal", "")
            dt_digitized = metadata.get("DateTimeDigitized", "")
            dt_modified = metadata.get("DateTime", "")
            if dt_original and dt_modified and dt_original != dt_modified:
                warnings.append(
                    f"Tanggal pembuatan ({dt_original}) berbeda dengan tanggal "
                    f"modifikasi ({dt_modified}). Gambar mungkin telah diedit."
                )
            if dt_original and dt_digitized and dt_original != dt_digitized:
                warnings.append(
                    f"DateTimeOriginal ({dt_original}) berbeda dengan "
                    f"DateTimeDigitized ({dt_digitized})."
                )

        is_suspicious = len(warnings) >= 2

        if is_suspicious:
            description = (
                f"Ditemukan {len(warnings)} indikasi mencurigakan pada metadata. "
                "Lihat detail peringatan di bawah."
            )
        elif warnings:
            description = (
                f"Ditemukan {len(warnings)} catatan pada metadata, "
                "namun tidak cukup kuat untuk menyimpulkan adanya manipulasi."
            )
        else:
            description = "Metadata tampak normal dan konsisten."

        return MetadataResult(
            metadata=metadata,
            warnings=warnings,
            is_suspicious=is_suspicious,
            description=description,
        )
