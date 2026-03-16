"""
ocr_engine.py — Moteur Tesseract 5 : prétraitement + OCR + confiance.
"""

import cv2
import numpy as np
from PIL import Image
# Ajouter en haut de src/ocr_engine.py
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# ── Configuration Tesseract ───────────────────────────────────────────────────
def _build_config() -> str:
    """Détecte automatiquement les langues disponibles et construit la config."""
    import subprocess
    try:
        result = subprocess.run(
            ["tesseract", "--list-langs"],
            capture_output=True, text=True
        )
        available = set(result.stdout.lower().split())
    except Exception:
        available = {"eng"}

    # Priorité : fra+ara, sinon fra seul, sinon eng
    if "fra" in available and "ara" in available:
        lang = "fra+ara"
    elif "fra" in available:
        lang = "fra"
    else:
        lang = "eng"

    return f"--oem 1 --psm 6 -l {lang}"

TESSERACT_CONFIG = _build_config()


def preprocess(image: Image.Image) -> Image.Image:
    """
    Pipeline de prétraitement :
    1. Niveaux de gris
    2. Débruitage léger
    3. Binarisation adaptative (Otsu)
    4. Correction d'inclinaison (deskew)
    5. Redimensionnement si trop petite
    """
    img = np.array(image.convert("RGB"))

    # 1. Niveaux de gris
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

    # 2. Débruitage
    gray = cv2.fastNlMeansDenoising(gray, h=10)

    # 3. Binarisation adaptative
    binary = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 31, 10
    )

    # 4. Correction d'inclinaison (deskew via moments)
    binary = _deskew(binary)

    # 5. Redimensionnement si image trop petite (DPI bas)
    h, w = binary.shape
    if w < 1000:
        scale = 1000 / w
        binary = cv2.resize(binary, None, fx=scale, fy=scale,
                            interpolation=cv2.INTER_CUBIC)

    return Image.fromarray(binary)


def _deskew(image: np.ndarray) -> np.ndarray:
    """Corrige l'inclinaison d'une image binarisée."""
    try:
        coords = np.column_stack(np.where(image < 128))
        if len(coords) < 10:
            return image
        angle = cv2.minAreaRect(coords)[-1]
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        if abs(angle) < 0.5:   # Pas besoin de corriger
            return image
        h, w = image.shape
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(
            image, M, (w, h),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REPLICATE
        )
        return rotated
    except Exception:
        return image


def extract_text(image: Image.Image) -> dict:
    """
    Lance Tesseract sur l'image prétraitée.
    Retourne :
      - text       : texte complet extrait
      - confidence : score moyen de confiance (0-100)
      - lines      : liste de lignes avec leur confiance individuelle
    """
    # Vérifier si le texte a été extrait directement (DOCX vectoriel)
    if hasattr(image, "_direct_text"):
        text = image._direct_text
        return {
            "text":       text,
            "confidence": 99.0,
            "lines":      [{"text": l, "conf": 99} for l in text.splitlines() if l.strip()],
            "method":     "direct_extraction"
        }

    # Prétraitement
    processed = preprocess(image)

    # OCR avec données détaillées (confiance par mot)
    try:
        data = pytesseract.image_to_data(
            processed,
            config=TESSERACT_CONFIG,
            output_type=pytesseract.Output.DICT
        )
    except Exception as e:
        raise RuntimeError(f"Erreur Tesseract : {e}")

    # Reconstruction lignes + calcul confiance
    lines_dict = {}
    confidences = []

    for i, word in enumerate(data["text"]):
        word = word.strip()
        if not word:
            continue
        conf = int(data["conf"][i])
        if conf < 0:
            continue
        line_num = data["line_num"][i]
        if line_num not in lines_dict:
            lines_dict[line_num] = {"words": [], "confs": []}
        lines_dict[line_num]["words"].append(word)
        lines_dict[line_num]["confs"].append(conf)
        confidences.append(conf)

    lines = []
    for line_num in sorted(lines_dict.keys()):
        line_text = " ".join(lines_dict[line_num]["words"])
        line_conf  = int(np.mean(lines_dict[line_num]["confs"])) if lines_dict[line_num]["confs"] else 0
        if line_text.strip():
            lines.append({"text": line_text, "conf": line_conf})

    full_text       = "\n".join(l["text"] for l in lines)
    avg_confidence  = round(float(np.mean(confidences)), 1) if confidences else 0.0

    return {
        "text":       full_text,
        "confidence": avg_confidence,
        "lines":      lines,
        "method":     "tesseract_lstm"
    }
