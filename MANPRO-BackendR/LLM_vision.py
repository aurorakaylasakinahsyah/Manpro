import os
import sys
import json
import mimetypes
from glob import iglob
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Ensure UTF-8 stdout
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

load_dotenv()

ALLOWED_CLASSES = [
    {"fruit": "guava", "disease": "Alternaria"},
    {"fruit": "mango", "disease": "Rot"},
    {"fruit": "mango", "disease": "Anthracnose"},
    {"fruit": "mango", "disease": "Alternaria"},
    {"fruit": "pomegranate", "disease": "Anthracnose"},
    {"fruit": "pomegranate", "disease": "Alternaria"},
    {"fruit": "pomegranate", "disease": "Rot"},
    {"fruit": "apple", "disease": "Alternaria"},
]

# Aliases untuk pencarian dataset agar lebih toleran terhadap penamaan folder/file
FRUIT_ALIASES = {
    "apple": ["apple"],
    "mango": ["mango", "mangga"],
    "guava": ["guava", "jambu"],
    "pomegranate": ["pomegranate", "delima"],
}

DISEASE_ALIASES = {
    "alternaria": ["alternaria", "blotch"],  # beberapa dataset apple memakai blotch
    "rot": ["rot", "decay"],
    "anthracnose": ["anthracnose"],
}


def _infer_mime(path: str) -> str:
    mime, _ = mimetypes.guess_type(path)
    return mime or "image/jpeg"


def _collect_fewshot_images(dataset_dir: str, per_class_limit: int = 2):
    """
    Kumpulkan contoh gambar few-shot dari dataset lokal.
    Aturan pencarian fleksibel: cari jalur yang mengandung nama buah dan penyakit.
    """
    fewshot = {}
    if not dataset_dir or not os.path.isdir(dataset_dir):
        return fewshot

    exts = ("*.jpg", "*.jpeg", "*.png")
    for cls in ALLOWED_CLASSES:
        fruit = cls["fruit"].lower()
        disease = cls["disease"].lower()
        key = f"{fruit}:{disease}"
        fewshot[key] = []

        # Cari file yang jalurnya memuat kedua kata kunci
        for pattern in exts:
            for path in iglob(os.path.join(dataset_dir, "**", pattern), recursive=True):
                p_lower = path.lower()
                fruit_keys = FRUIT_ALIASES.get(fruit, [fruit])
                disease_keys = DISEASE_ALIASES.get(disease, [disease])
                if any(fk in p_lower for fk in fruit_keys) and any(dk in p_lower for dk in disease_keys):
                    fewshot[key].append(path)
                    if len(fewshot[key]) >= per_class_limit:
                        break
            if len(fewshot[key]) >= per_class_limit:
                break

    return fewshot


def analyze_fruit_disease(image_path: str) -> dict:
    """
    Klasifikasi penyakit buah menggunakan Gemini Vision dan hasil analisis lengkap.

    Returns JSON-safe dict with fields: fruit, disease, confidence, reasons,
    symptoms, summary, control, treatment, extra_info, environment_factors.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY tidak ditemukan di environment variables")

    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image tidak ditemukan: {image_path}")

    print(f"[LOG] Inisialisasi Gemini client", file=sys.stderr)
    client = genai.Client(api_key=api_key)

    mime_type = _infer_mime(image_path)
    print(f"[LOG] Membaca gambar: {image_path} ({mime_type})", file=sys.stderr)
    with open(image_path, "rb") as f:
        img_bytes = f.read()

    img_part = types.Part.from_bytes(mime_type=mime_type, data=img_bytes)

    # Enumerasi kelas agar model memilih salah satu yang valid.
    classes_text = "\n".join([f"- {c['fruit']}: {c['disease']}" for c in ALLOWED_CLASSES])

    system_prompt = (
        "Anda adalah pakar patologi tanaman. Klasifikasikan penyakit dari gambar buah "
        "(apel, mangga, jambu biji, delima) menjadi salah satu kelas yang tersedia. "
        "Jawab dalam bahasa Indonesia. Gunakan observasi visual seperti bercak, "
        "warna, pola lesi, tekstur, dan lokasi pada buah untuk alasan Anda."
    )

    user_prompt = f"""
TUGAS:
1) Pilih tepat SATU pasangan (fruit, disease) dari daftar berikut:
{classes_text}

2) Berikan hasil dalam JSON DENGAN FORMAT PASTI berikut (jangan ada teks di luar JSON):
{{
  "fruit": "apple|mango|guava|pomegranate",
  "disease": "Alternaria|Anthracnose|Rot",
  "confidence": 0.0-1.0,
  "reasons": ["alasan singkat berbasis observasi visual"],
  "symptoms": ["gejala khas pada buah"],
  "summary": "ringkasan penyakit pada buah",
  "control": ["pengendalian (cultural/monitoring/pruning)"] ,
  "treatment": ["pengobatan (mis. fungisida sesuai label, bio-control)"] ,
  "extra_info": ["informasi tambahan terkait penyakit pada tanaman"],
  "environment_factors": ["kelembapan, suhu, curah hujan, ventilasi kebun, dll"]
}}

CATATAN:
- Pastikan "fruit" dan "disease" cocok dengan salah satu kelas yang disediakan.
- Jika ragu, tetap pilih kelas TERDEKAT dan turunkan "confidence".
- Hindari diagnosis umum di luar pilihan. Jangan prediksi varietas.
"""

    # Siapkan parts dengan gambar utama + optional few-shot dari dataset
    parts = [types.Part(text=system_prompt), img_part, types.Part(text=user_prompt)]

    dataset_dir = os.environ.get("DATASET_DIR", "")
    per_class_limit = int(os.environ.get("FEWSHOT_PER_CLASS", "1"))
    fewshot = _collect_fewshot_images(dataset_dir, per_class_limit=per_class_limit)

    added = 0
    for key, paths in fewshot.items():
        if not paths:
            continue
        fruit, disease = key.split(":", 1)
        # Beri konteks bahwa gambar berikut contoh kelas tertentu
        parts.append(types.Part(text=f"Contoh referensi kelas: {fruit} - {disease}"))
        for p in paths:
            try:
                mt = _infer_mime(p)
                with open(p, "rb") as rf:
                    parts.append(types.Part.from_bytes(mime_type=mt, data=rf.read()))
                added += 1
            except Exception as e:
                print(f"[WARN] Gagal load few-shot {p}: {e}", file=sys.stderr)

    print(f"[LOG] Mengirim request ke Gemini Vision (few-shot: {added} images)", file=sys.stderr)
    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[types.Content(role="user", parts=parts)],
        config={
            "temperature": 0.2,
            "top_p": 0.9,
            "top_k": 40,
            "max_output_tokens": 2000,
            "response_mime_type": "application/json",
        },
    )

    print("[LOG] Response diterima", file=sys.stderr)
    # response.text diharapkan JSON karena response_mime_type
    try:
        return json.loads(response.text)
    except Exception:
        # fallback ringan jika output bukan JSON
        return {
            "fruit": "unknown",
            "disease": "unknown",
            "confidence": 0.0,
            "reasons": ["Output bukan JSON terstruktur"],
            "symptoms": [],
            "summary": "Tidak dapat mem-parsing keluaran model.",
            "control": [],
            "treatment": [],
            "extra_info": [],
            "environment_factors": []
        }


if __name__ == "__main__":
    # Argumen: image_path
    if len(sys.argv) < 2:
        print("[ERROR] Usage: python LLM_vision.py <image_path>", file=sys.stderr)
        print(json.dumps({"success": False, "error": "Missing image_path"}))
        sys.exit(1)

    image_path = sys.argv[1]
    try:
        result = analyze_fruit_disease(image_path)
        print(json.dumps({"success": True, "result": result}, ensure_ascii=False))
        sys.exit(0)
    except Exception as e:
        print(f"[ERROR] {str(e)}", file=sys.stderr)
        print(json.dumps({"success": False, "error": str(e)}))
        sys.exit(1)
