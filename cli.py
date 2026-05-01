"""Command-line interface for Image Manipulation Detection."""

from __future__ import annotations

import argparse
import sys

from detector import ImageManipulationDetector


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Deteksi Manipulasi Gambar — Pengolahan Citra Digital"
    )
    parser.add_argument("image", help="Path ke file gambar yang akan dianalisis")
    parser.add_argument(
        "-o", "--output", default="results", help="Direktori output (default: results)"
    )
    args = parser.parse_args()

    detector = ImageManipulationDetector(output_dir=args.output)
    print(f"Menganalisis: {args.image}\n")

    try:
        report = detector.analyze(args.image)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print("=" * 60)
    print(f"  SKOR KESELURUHAN: {report.overall_score:.1f} / 100")
    print(f"  KESIMPULAN: {report.overall_verdict}")
    print("=" * 60)

    sections = [
        ("Error Level Analysis", report.ela.description),
        ("Copy-Move Detection", report.copy_move.description),
        ("Noise Analysis", report.noise.description),
        ("Metadata Analysis", report.metadata.description),
    ]

    for title, desc in sections:
        print(f"\n--- {title} ---")
        print(desc)

    if report.metadata.warnings:
        print("\n--- Peringatan Metadata ---")
        for w in report.metadata.warnings:
            print(f"  ⚠ {w}")

    print(f"\nHasil visualisasi tersimpan di: {args.output}/")
    for key, path in report.result_paths.items():
        print(f"  - {key}: {path}")


if __name__ == "__main__":
    main()
