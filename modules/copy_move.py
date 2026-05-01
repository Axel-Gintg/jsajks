"""Copy-Move Forgery Detection module.

Detects regions of an image that have been copied and pasted within the same
image.  Uses ORB feature matching to find clusters of similar keypoints that
have been displaced by roughly the same offset vector.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class CopyMoveResult:
    """Container for copy-move detection results."""

    result_image: np.ndarray       # Annotated image (BGR, uint8)
    matches_found: int             # Number of suspicious match pairs
    clusters_found: int            # Number of displacement clusters
    is_suspicious: bool
    description: str


class CopyMoveDetector:
    """Detect copy-move forgery using ORB feature matching."""

    def __init__(
        self,
        n_features: int = 10000,
        match_threshold: float = 0.75,
        min_distance: int = 40,
        min_cluster_size: int = 5,
    ) -> None:
        self.n_features = n_features
        self.match_threshold = match_threshold
        self.min_distance = min_distance
        self.min_cluster_size = min_cluster_size

    def analyze(self, image_path: str) -> CopyMoveResult:
        image = cv2.imread(image_path)
        if image is None:
            raise FileNotFoundError(f"Cannot read image: {image_path}")

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # Detect keypoints & descriptors with ORB
        orb = cv2.ORB_create(nfeatures=self.n_features)
        keypoints, descriptors = orb.detectAndCompute(gray, None)

        if descriptors is None or len(keypoints) < 2:
            return CopyMoveResult(
                result_image=image.copy(),
                matches_found=0,
                clusters_found=0,
                is_suspicious=False,
                description="Tidak cukup fitur terdeteksi untuk analisis copy-move.",
            )

        # Brute-force match descriptors against themselves
        bf = cv2.BFMatcher(cv2.NORM_HAMMING)
        matches = bf.knnMatch(descriptors, descriptors, k=3)

        # Keep good matches that are NOT the same keypoint and spatially far enough
        good_matches: list[tuple[cv2.DMatch, int, int]] = []
        for match_group in matches:
            for m in match_group:
                qi, ti = m.queryIdx, m.trainIdx
                if qi == ti:
                    continue
                if m.distance > self.match_threshold * 256:
                    continue
                pt1 = np.array(keypoints[qi].pt)
                pt2 = np.array(keypoints[ti].pt)
                dist = np.linalg.norm(pt1 - pt2)
                if dist < self.min_distance:
                    continue
                good_matches.append((m, qi, ti))

        # Cluster matches by displacement vector
        clusters = self._cluster_matches(keypoints, good_matches)

        result_img = image.copy()
        for cluster in clusters:
            for qi, ti in cluster:
                pt1 = tuple(map(int, keypoints[qi].pt))
                pt2 = tuple(map(int, keypoints[ti].pt))
                cv2.line(result_img, pt1, pt2, (0, 0, 255), 1)
                cv2.circle(result_img, pt1, 4, (255, 0, 0), -1)
                cv2.circle(result_img, pt2, 4, (0, 255, 0), -1)

        is_suspicious = len(clusters) > 0

        if is_suspicious:
            description = (
                f"Terdeteksi {len(clusters)} kelompok pasangan titik yang "
                f"mencurigakan ({len(good_matches)} pasangan total). "
                f"Garis merah menghubungkan area yang kemungkinan di-copy-paste."
            )
        else:
            description = (
                f"Tidak ditemukan pola copy-move yang signifikan "
                f"({len(good_matches)} pasangan ditemukan, namun tidak "
                f"membentuk kelompok yang mencurigakan)."
            )

        return CopyMoveResult(
            result_image=result_img,
            matches_found=len(good_matches),
            clusters_found=len(clusters),
            is_suspicious=is_suspicious,
            description=description,
        )

    def _cluster_matches(
        self,
        keypoints: list[cv2.KeyPoint],
        matches: list[tuple[cv2.DMatch, int, int]],
    ) -> list[list[tuple[int, int]]]:
        """Group matches by similar displacement vectors."""
        if not matches:
            return []

        displacements: list[tuple[float, float, int, int]] = []
        for _m, qi, ti in matches:
            pt1 = np.array(keypoints[qi].pt)
            pt2 = np.array(keypoints[ti].pt)
            dx, dy = pt2 - pt1
            displacements.append((dx, dy, qi, ti))

        # Simple grid-based clustering on displacement space
        bin_size = 20
        bins: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for dx, dy, qi, ti in displacements:
            key = (int(round(dx / bin_size)), int(round(dy / bin_size)))
            bins.setdefault(key, []).append((qi, ti))

        clusters = [v for v in bins.values() if len(v) >= self.min_cluster_size]
        return clusters
