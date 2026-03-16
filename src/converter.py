"""
converter.py — Convertit PDF, DOCX et images en liste de PIL Images
prêtes pour Tesseract.
"""

import os
from pathlib import Path
from PIL import Image


def load_file(filepath: str) -> list[Image.Image]:
    """
    Détecte le type de fichier et retourne une liste de PIL Images
    (une par page / slide).
    """
    path = Path(filepath)
    ext  = path.suffix.lower()

    if ext == ".pdf":
        return _pdf_to_images(filepath)
    elif ext in (".docx", ".doc"):
        return _docx_to_images(filepath)
    elif ext in (".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp"):
        return _image_to_list(filepath)
    else:
        raise ValueError(f"Format non supporté : {ext}")


def _pdf_to_images(filepath: str) -> list[Image.Image]:
    """Convertit chaque page PDF en image PNG (300 DPI)."""
    try:
        from pdf2image import convert_from_path
        pages = convert_from_path(filepath, dpi=300)
        return pages
    except Exception as e:
        raise RuntimeError(f"Erreur conversion PDF : {e}")


def _docx_to_images(filepath: str) -> list[Image.Image]:
    """
    Pour les DOCX : extrait le texte vectoriel directement
    (plus fiable que la conversion image pour le texte natif).
    Retourne une 'pseudo-image' blanche avec le texte rendu,
    ET signale que le texte est déjà disponible directement.
    """
    try:
        import docx
        doc = docx.Document(filepath)

        # Collecte tout le texte du DOCX
        lines = []
        for para in doc.paragraphs:
            if para.text.strip():
                lines.append(para.text)
        # Tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    lines.append(row_text)

        full_text = "\n".join(lines)

        # Créer une image blanche avec le texte (pour uniformiser le pipeline)
        from PIL import ImageDraw, ImageFont
        img = Image.new("RGB", (2480, max(3508, 60 * len(lines))), color="white")
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
        except Exception:
            font = ImageFont.load_default()

        y = 40
        for line in lines:
            draw.text((40, y), line, fill="black", font=font)
            y += 50

        # Stocker le texte extrait directement pour l'utiliser sans OCR
        img._direct_text = full_text
        return [img]

    except Exception as e:
        raise RuntimeError(f"Erreur lecture DOCX : {e}")


def _image_to_list(filepath: str) -> list[Image.Image]:
    """Charge une image et la retourne dans une liste."""
    img = Image.open(filepath)
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    return [img]
