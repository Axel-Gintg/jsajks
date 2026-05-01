"""Error Level Analysis (ELA) module.

ELA works by re-saving the image at a known JPEG quality level and comparing
the re-compressed version with the original.  Regions that were manipulated
(spliced, cloned, or retouched) tend to have a different error-level
signature from the rest of the image.
"""

from __future__ import annotations

import io
from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image


@dataclass
class ELAResult:
    """Container for ELA analysis results."""

    ela_image: np.ndarray          # Visual ELA heatmap (BGR, uint8)
    mean_error: float              # Mean error across the whole image
    max_error: float               # Maximum error found
    suspicious_ratio: float        # Ratio of pixels above the threshold
    is_suspicious: bool            # Quick flag
    description: str               # Human-readable summary


class ErrorLevelAnalysis:
    """Perform Error Level Analysis on an image."""

    def __init__(self, quality: int = 90, scale: int = 15, threshold: int = 40) -> None:
        self.quality = quality
        self.scale = scale
        self.threshold = threshold

    def analyze(self, image_path: str) -> ELAResult:
        original = Image.open(image_path).convert("RGB")

        # Re-save at the target quality
        buffer = io.BytesIO()
        original.save(buffer, format="JPEG", quality=self.quality)
        buffer.seek(0)
        resaved = Image.open(buffer).convert("RGB")

        # Compute the absolute difference
        orig_arr = np.array(original, dtype=np.float64)
        resaved_arr = np.array(resaved, dtype=np.float64)
        diff = np.abs(orig_arr - resaved_arr)

        # Scale for visibility
        ela_scaled = np.clip(diff * self.scale, 0, 255).astype(np.uint8)
        ela_bgr = cv2.cvtColor(ela_scaled, cv2.COLOR_RGB2BGR)

        # Statistics
        gray_diff = np.mean(diff, axis=2)
        mean_error = float(np.mean(gray_diff))
        max_error = float(np.max(gray_diff))
        suspicious_pixels = np.sum(gray_diff > self.threshold)
        total_pixels = gray_diff.size
        suspicious_ratio = float(suspicious_pixels / total_pixels)

        is_suspicious = suspicious_ratio > 0.05

        if is_suspicious:
            description = (
                f"Terdeteksi kemungkinan manipulasi. "
                f"{suspicious_ratio * 100:.1f}% piksel menunjukkan error level "
                f"tinggi (rata-rata error: {mean_error:.2f}, maks: {max_error:.2f}). "
                f"Area yang lebih terang pada peta ELA menunjukkan kemungkinan "
                f"area yang dimanipulasi."
            )
        else:
            description = (
                f"Gambar tampak konsisten. Hanya {suspicious_ratio * 100:.1f}% "
                f"piksel yang menunjukkan error level tinggi "
                f"(rata-rata error: {mean_error:.2f}, maks: {max_error:.2f})."
            )

        return ELAResult(
            ela_image=ela_bgr,
            mean_error=mean_error,
            max_error=max_error,
            suspicious_ratio=suspicious_ratio,
            is_suspicious=is_suspicious,
            description=description,
        )
