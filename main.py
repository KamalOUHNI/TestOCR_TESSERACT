#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════╗
║          OCR pipeline — Tesseract 5 Pipeline                 ║
║   Extraction de texte : PDF · DOCX · Images                  ║
║   Détection : IBAN · CIN · RIB · Montants · Dates            ║
║   100% Local — Conforme Loi n° 05-20                         ║
╚══════════════════════════════════════════════════════════════╝

Usage :
    python main.py                        # traite tous les fichiers de input/
    python main.py fichier.pdf            # traite un fichier spécifique
    python main.py doc1.pdf doc2.png      # traite plusieurs fichiers
"""

import sys
import os
import time
from datetime import datetime
from pathlib import Path

# Ajouter src/ au path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from converter      import load_file
from ocr_engine     import extract_text
from postprocessor  import process as postprocess
from reporter       import print_file_result, print_summary, save_results

# ── Répertoires ───────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent
INPUT_DIR  = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".doc", ".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp"}


def process_file(filepath: str) -> dict:
    """
    Pipeline complet pour un fichier :
    1. Conversion → images
    2. OCR Tesseract (page par page)
    3. Post-traitement (nettoyage + patterns spécifiques)
    """
    filename = Path(filepath).name
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        # 1. Conversion
        pages = load_file(filepath)
        n_pages = len(pages)

        # 2. OCR — traitement de toutes les pages
        all_text   = []
        all_conf   = []
        all_lines  = []
        method     = "tesseract_lstm"

        for page_idx, page_img in enumerate(pages):
            ocr_result = extract_text(page_img)
            all_text.append(ocr_result["text"])
            all_conf.append(ocr_result["confidence"])
            all_lines.extend(ocr_result["lines"])
            method = ocr_result["method"]

        full_text  = "\n\n".join(t for t in all_text if t.strip())
        avg_conf   = round(sum(all_conf) / len(all_conf), 1) if all_conf else 0.0

        # 3. Post-traitement
        post_result = postprocess(full_text)

        return {
            "filename":  filename,
            "filepath":  filepath,
            "timestamp": timestamp,
            "success":   True,
            "n_pages":   n_pages,
            "ocr": {
                "text":       full_text,
                "confidence": avg_conf,
                "lines":      all_lines,
                "method":     method,
            },
            "post": post_result,
        }

    except Exception as e:
        return {
            "filename":  filename,
            "filepath":  filepath,
            "timestamp": timestamp,
            "success":   False,
            "n_pages":   0,
            "error":     str(e),
            "ocr":  {"confidence": 0, "text": "", "lines": [], "method": "none"},
            "post": {"clean_text": "", "patterns": {}, "critical_fields": [], "n_patterns": 0},
        }


def collect_input_files(args: list[str]) -> list[str]:
    """Collecte les fichiers à traiter depuis les arguments ou le dossier input/."""
    if args:
        files = []
        for arg in args:
            p = Path(arg)
            if not p.exists():
                # Chercher dans input/ si chemin relatif
                p = INPUT_DIR / arg
            if p.exists() and p.suffix.lower() in SUPPORTED_EXTENSIONS:
                files.append(str(p))
            else:
                print(f"⚠ Fichier ignoré (introuvable ou format non supporté) : {arg}")
        return files
    else:
        # Tous les fichiers du dossier input/
        INPUT_DIR.mkdir(exist_ok=True)
        files = [
            str(f) for f in sorted(INPUT_DIR.iterdir())
            if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
        ]
        return files


def banner():
    """Affiche la bannière de démarrage."""
    try:
        from rich.console import Console
        from rich.panel import Panel
        c = Console()
        c.print(Panel(
            "[bold white]OCR pipeline[/]  —  Tesseract 5 · LSTM · fra+ara\n"
            "[dim]Extraction locale · Conforme Loi 05-20 · 100% On-Premise[/]",
            title="[bold blue]🏦 Système de Classification[/]",
            border_style="blue",
            padding=(0, 2),
        ))
    except ImportError:
        print("=" * 62)
        print("  OCR pipeline — Tesseract 5")
        print("=" * 62)


def main():
    banner()

    args  = sys.argv[1:]
    files = collect_input_files(args)

    if not files:
        try:
            from rich.console import Console
            Console().print(
                "\n[yellow]⚠  Aucun fichier trouvé.[/]\n"
                "  Déposez vos fichiers dans [bold]input/[/] puis relancez.\n"
                "  Formats supportés : PDF, DOCX, PNG, JPG, TIFF, BMP\n"
            )
        except ImportError:
            print("\n⚠  Aucun fichier trouvé dans input/")
            print("  Formats supportés : PDF, DOCX, PNG, JPG, TIFF, BMP\n")
        return

    all_results = []

    for filepath in files:
        filename = Path(filepath).name
        try:
            from rich.console import Console
            Console().print(f"\n[cyan]⏳ Traitement :[/] [bold]{filename}[/]")
        except ImportError:
            print(f"\n⏳ Traitement : {filename}")

        t0     = time.perf_counter()
        result = process_file(filepath)
        duration = time.perf_counter() - t0
        result["duration"] = round(duration, 2)

        print_file_result(filename, result, duration)
        all_results.append(result)

    # Sauvegarde + résumé global
    save_results(all_results, str(OUTPUT_DIR))
    print_summary(all_results)


if __name__ == "__main__":
    main()
