# Deteksi Manipulasi Gambar — Pengolahan Citra Digital

Program pengolahan citra digital untuk mendeteksi manipulasi gambar menggunakan
berbagai teknik analisis forensik.

## Fitur

| Teknik | Deskripsi |
|--------|-----------|
| **Error Level Analysis (ELA)** | Mendeteksi perbedaan level kompresi JPEG untuk menemukan area yang dimanipulasi |
| **Deteksi Copy-Move** | Mendeteksi area yang di-copy-paste dalam gambar menggunakan ORB feature matching |
| **Analisis Noise** | Menganalisis distribusi noise untuk menemukan inkonsistensi antar area |
| **Analisis Metadata** | Memeriksa data EXIF untuk tanda-tanda pengeditan (software, tanggal, dll.) |

## Instalasi

```bash
# Clone repository
git clone <repo-url>
cd image-manipulation-detection

# Buat virtual environment (opsional tapi disarankan)
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Penggunaan

### Web UI

```bash
python app.py
```

Buka browser dan kunjungi `http://localhost:5000`. Upload gambar yang ingin
dianalisis melalui antarmuka web.

### Command Line

```bash
python cli.py path/ke/gambar.jpg
python cli.py path/ke/gambar.jpg -o output_folder
```

## Cara Kerja

### 1. Error Level Analysis (ELA)
Gambar disimpan ulang pada kualitas JPEG tertentu, lalu selisih antara
gambar asli dan hasil re-kompresi dihitung. Area yang dimanipulasi akan
menunjukkan level error yang berbeda dari area asli.

### 2. Deteksi Copy-Move
Menggunakan detektor fitur ORB (Oriented FAST and Rotated BRIEF) untuk
menemukan titik-titik kunci yang mirip namun berlokasi jauh satu sama lain.
Jika ditemukan kelompok pasangan fitur dengan vektor perpindahan yang sama,
ini mengindikasikan adanya operasi copy-paste.

### 3. Analisis Noise
Komponen noise frekuensi tinggi diekstrak menggunakan filter median, lalu
distribusi noise dianalisis per blok. Area yang berasal dari sumber berbeda
atau yang telah diproses akan memiliki profil noise yang berbeda.

### 4. Analisis Metadata
Data EXIF diperiksa untuk menemukan:
- Software pengeditan (Photoshop, GIMP, dll.)
- Ketidakcocokan tanggal pembuatan vs modifikasi
- Metadata yang hilang atau tidak lengkap

## Struktur Proyek

```
image-manipulation-detection/
├── app.py              # Flask web server
├── cli.py              # Command-line interface
├── detector.py         # Pipeline deteksi utama
├── requirements.txt    # Dependencies
├── modules/
│   ├── __init__.py
│   ├── ela.py          # Error Level Analysis
│   ├── copy_move.py    # Deteksi Copy-Move
│   ├── noise.py        # Analisis Noise
│   └── metadata.py     # Analisis Metadata
├── static/
│   ├── css/style.css   # Stylesheet
│   ├── js/app.js       # Frontend JavaScript
│   ├── uploads/        # Gambar yang diunggah
│   └── results/        # Hasil analisis
└── templates/
    └── index.html      # Template HTML
```

## Teknologi

- **Python 3.10+**
- **OpenCV** — Pengolahan citra dan deteksi fitur
- **Pillow** — Pembacaan gambar dan metadata EXIF
- **NumPy** — Komputasi numerik
- **SciPy** — Filter dan analisis sinyal
- **scikit-image** — Algoritma pengolahan citra
- **Flask** — Web framework

## Catatan Penting

Hasil analisis bersifat **indikatif** dan bukan merupakan bukti forensik
definitif. Beberapa gambar yang telah dikompresi ulang atau diproses oleh
platform media sosial bisa memberikan hasil false-positive.

## Lisensi

MIT License
