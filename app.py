"""Flask web application for Image Manipulation Detection."""

from __future__ import annotations

import os
import uuid

from flask import Flask, render_template, request, jsonify, send_from_directory

from detector import ImageManipulationDetector

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB
app.config["UPLOAD_FOLDER"] = os.path.join("static", "uploads")
app.config["RESULT_FOLDER"] = os.path.join("static", "results")

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "bmp", "tiff", "webp"}


def _allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    if "image" not in request.files:
        return jsonify({"error": "Tidak ada file gambar yang diunggah."}), 400

    file = request.files["image"]
    if file.filename == "" or file.filename is None:
        return jsonify({"error": "Nama file kosong."}), 400

    if not _allowed_file(file.filename):
        return jsonify({"error": "Format file tidak didukung. Gunakan PNG, JPG, BMP, TIFF, atau WebP."}), 400

    # Save uploaded file
    ext = file.filename.rsplit(".", 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    upload_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
    file.save(upload_path)

    # Run analysis
    result_dir = app.config["RESULT_FOLDER"]
    os.makedirs(result_dir, exist_ok=True)
    detector = ImageManipulationDetector(output_dir=result_dir)

    try:
        report = detector.analyze(upload_path)
    except Exception as exc:
        return jsonify({"error": f"Gagal menganalisis gambar: {exc}"}), 500

    # Build response
    response = {
        "original": f"/{upload_path}",
        "overall_score": round(report.overall_score, 1),
        "overall_verdict": report.overall_verdict,
        "is_suspicious": report.is_suspicious,
        "analyses": {
            "ela": {
                "title": "Error Level Analysis (ELA)",
                "image": f"/{report.result_paths['ela']}",
                "description": report.ela.description,
                "is_suspicious": report.ela.is_suspicious,
                "details": {
                    "Rata-rata Error": f"{report.ela.mean_error:.2f}",
                    "Error Maksimum": f"{report.ela.max_error:.2f}",
                    "Rasio Piksel Mencurigakan": f"{report.ela.suspicious_ratio * 100:.1f}%",
                },
            },
            "copy_move": {
                "title": "Deteksi Copy-Move",
                "image": f"/{report.result_paths['copy_move']}",
                "description": report.copy_move.description,
                "is_suspicious": report.copy_move.is_suspicious,
                "details": {
                    "Pasangan Fitur Ditemukan": str(report.copy_move.matches_found),
                    "Kelompok Mencurigakan": str(report.copy_move.clusters_found),
                },
            },
            "noise": {
                "title": "Analisis Noise",
                "image": f"/{report.result_paths['noise']}",
                "description": report.noise.description,
                "is_suspicious": report.noise.is_suspicious,
                "details": {
                    "Std Deviasi Noise Global": f"{report.noise.global_noise_std:.2f}",
                    "Variasi Noise Antar Blok": f"{report.noise.block_std_variation:.2f}",
                },
            },
            "metadata": {
                "title": "Analisis Metadata",
                "description": report.metadata.description,
                "is_suspicious": report.metadata.is_suspicious,
                "warnings": report.metadata.warnings,
                "metadata": report.metadata.metadata,
            },
        },
    }

    return jsonify(response)


@app.route("/static/<path:filename>")
def serve_static(filename: str):
    return send_from_directory("static", filename)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
