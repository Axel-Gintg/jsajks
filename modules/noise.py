"""Noise Analysis module.

Analyses the noise pattern of an image.  Manipulated regions often have a
different noise profile from the rest of the image because they originate
from a different source or have been processed differently.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from scipy import ndimage


@dataclass
class NoiseResult:
    """Container for noise analysis results."""

    noise_map: np.ndarray          # Visual noise map (BGR, uint8)
    global_noise_std: float        # Noise std-dev across the whole image
    block_std_variation: float     # Variation of noise levels across blocks
    is_suspicious: bool
    description: str


class NoiseAnalysis:
    """Analyse noise distribution to detect inconsistencies."""

    def __init__(self, block_size: int = 64, sensitivity: float = 1.5) -> None:
        self.block_size = block_size
        self.sensitivity = sensitivity

    def analyze(self, image_path: str) -> NoiseResult:
        image = cv2.imread(image_path)
        if image is None:
            raise FileNotFoundError(f"Cannot read image: {image_path}")

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float64)

        # Extract high-frequency noise using a Laplacian-based method
        noise = self._extract_noise(gray)

        # Build a block-wise noise level map
        h, w = gray.shape
        bs = self.block_size
        rows, cols = h // bs, w // bs

        block_stds: list[float] = []
        noise_level_map = np.zeros((rows, cols), dtype=np.float64)

        for r in range(rows):
            for c in range(cols):
                block = noise[r * bs : (r + 1) * bs, c * bs : (c + 1) * bs]
                std = float(np.std(block))
                noise_level_map[r, c] = std
                block_stds.append(std)

        global_noise_std = float(np.std(noise))
        block_std_variation = float(np.std(block_stds)) if block_stds else 0.0

        # Normalise to a visual map
        if noise_level_map.max() > noise_level_map.min():
            norm_map = (
                (noise_level_map - noise_level_map.min())
                / (noise_level_map.max() - noise_level_map.min())
                * 255
            ).astype(np.uint8)
        else:
            norm_map = np.zeros_like(noise_level_map, dtype=np.uint8)

        # Resize to original image size
        color_map = cv2.applyColorMap(
            cv2.resize(norm_map, (w, h), interpolation=cv2.INTER_NEAREST),
            cv2.COLORMAP_JET,
        )

        is_suspicious = block_std_variation > self.sensitivity

        if is_suspicious:
            description = (
                f"Pola noise tidak konsisten terdeteksi. "
                f"Variasi noise antar blok: {block_std_variation:.2f} "
                f"(ambang batas: {self.sensitivity:.2f}). "
                f"Area berwarna merah/kuning pada peta noise menunjukkan "
                f"tingkat noise yang berbeda, yang bisa mengindikasikan manipulasi."
            )
        else:
            description = (
                f"Pola noise cukup konsisten. "
                f"Variasi noise antar blok: {block_std_variation:.2f} "
                f"(ambang batas: {self.sensitivity:.2f}). "
                f"Tidak ada inkonsistensi noise yang signifikan terdeteksi."
            )

        return NoiseResult(
            noise_map=color_map,
            global_noise_std=global_noise_std,
            block_std_variation=block_std_variation,
            is_suspicious=is_suspicious,
            description=description,
        )

    @staticmethod
    def _extract_noise(gray: np.ndarray) -> np.ndarray:
        """Extract the high-frequency noise component."""
        # Median filter removes noise while preserving edges
        denoised = ndimage.median_filter(gray, size=3)
        noise = gray - denoised
        return noise
