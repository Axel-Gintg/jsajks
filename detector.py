"""Main detection pipeline.

Orchestrates all analysis modules and produces a combined report.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

import cv2

from modules.ela import ELAResult, ErrorLevelAnalysis
from modules.copy_move import CopyMoveDetector, CopyMoveResult
from modules.noise import NoiseAnalysis, NoiseResult
from modules.metadata import MetadataAnalysis, MetadataResult


@dataclass
class DetectionReport:
    """Aggregated report from all analysis modules."""

    image_path: str
    ela: ELAResult
    copy_move: CopyMoveResult
    noise: NoiseResult
    metadata: MetadataResult
    overall_score: float = 0.0
    overall_verdict: str = ""
    result_paths: dict[str, str] = field(default_factory=dict)

    @property
    def is_suspicious(self) -> bool:
        return self.overall_score >= 50.0


class ImageManipulationDetector:
    """Run the full detection pipeline on an image."""

    def __init__(self, output_dir: str = "results") -> None:
        self.output_dir = output_dir
        self.ela = ErrorLevelAnalysis()
        self.copy_move = CopyMoveDetector()
        self.noise = NoiseAnalysis()
        self.metadata_analyzer = MetadataAnalysis()

    def analyze(self, image_path: str) -> DetectionReport:
        if not os.path.isfile(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")

        os.makedirs(self.output_dir, exist_ok=True)
        base = os.path.splitext(os.path.basename(image_path))[0]

        # Run all analyses
        ela_result = self.ela.analyze(image_path)
        copy_move_result = self.copy_move.analyze(image_path)
        noise_result = self.noise.analyze(image_path)
        metadata_result = self.metadata_analyzer.analyze(image_path)

        # Save result images
        result_paths: dict[str, str] = {}
        ela_path = os.path.join(self.output_dir, f"{base}_ela.png")
        cv2.imwrite(ela_path, ela_result.ela_image)
        result_paths["ela"] = ela_path

        cm_path = os.path.join(self.output_dir, f"{base}_copy_move.png")
        cv2.imwrite(cm_path, copy_move_result.result_image)
        result_paths["copy_move"] = cm_path

        noise_path = os.path.join(self.output_dir, f"{base}_noise.png")
        cv2.imwrite(noise_path, noise_result.noise_map)
        result_paths["noise"] = noise_path

        # Compute overall score (0-100)
        score = self._compute_score(
            ela_result, copy_move_result, noise_result, metadata_result
        )

        if score >= 75:
            verdict = (
                "SANGAT MENCURIGAKAN — Kemungkinan besar gambar telah dimanipulasi."
            )
        elif score >= 50:
            verdict = (
                "MENCURIGAKAN — Beberapa indikator menunjukkan kemungkinan manipulasi."
            )
        elif score >= 25:
            verdict = (
                "SEDIKIT MENCURIGAKAN — Ada beberapa anomali kecil, "
                "namun bisa juga disebabkan oleh kompresi normal."
            )
        else:
            verdict = (
                "KEMUNGKINAN ASLI — Tidak ditemukan indikasi manipulasi yang signifikan."
            )

        return DetectionReport(
            image_path=image_path,
            ela=ela_result,
            copy_move=copy_move_result,
            noise=noise_result,
            metadata=metadata_result,
            overall_score=score,
            overall_verdict=verdict,
            result_paths=result_paths,
        )

    @staticmethod
    def _compute_score(
        ela: ELAResult,
        cm: CopyMoveResult,
        noise: NoiseResult,
        meta: MetadataResult,
    ) -> float:
        """Weighted scoring across all analyses (0–100)."""
        score = 0.0

        # ELA contribution (0-35)
        if ela.is_suspicious:
            score += min(35, 15 + ela.suspicious_ratio * 200)
        else:
            score += ela.suspicious_ratio * 100

        # Copy-Move contribution (0-30)
        if cm.is_suspicious:
            score += min(30, 15 + cm.clusters_found * 5)

        # Noise contribution (0-20)
        if noise.is_suspicious:
            score += min(20, 10 + noise.block_std_variation * 3)

        # Metadata contribution (0-15)
        warning_count = len(meta.warnings)
        score += min(15, warning_count * 5)

        return min(100.0, score)
