"""
reporter.py — Génère les rapports console (rich) et fichiers (txt + json).
"""

import json
import os
from datetime import datetime
from pathlib import Path

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.text import Text
    from rich import box
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

console = Console() if RICH_AVAILABLE else None


def _conf_color(conf: float) -> str:
    if conf >= 85:  return "green"
    if conf >= 60:  return "yellow"
    return "red"


def print_file_result(filename: str, result: dict, duration: float):
    """Affiche le résultat d'un fichier dans la console."""
    if not RICH_AVAILABLE:
        _print_plain(filename, result, duration)
        return

    conf  = result["ocr"]["confidence"]
    pages = result["n_pages"]
    color = _conf_color(conf)

    # En-tête
    console.print()
    console.print(Panel(
        f"[bold white]{filename}[/]  —  {pages} page(s)  —  "
        f"[{color}]Confiance : {conf}%[/]  —  "
        f"[cyan]{duration:.1f}s[/]",
        title="[bold blue]📄 CDM OCR — Résultat d'extraction[/]",
        border_style="blue",
    ))

    # Patterns détectés
    patterns = result["post"]["patterns"]
    if patterns:
        table = Table(
            title="Champs bancaires détectés",
            box=box.ROUNDED,
            border_style="green",
            show_header=True,
            header_style="bold white on dark_green",
        )
        table.add_column("Type",    style="bold cyan",  width=22)
        table.add_column("Valeur(s) détectée(s)", style="white", width=45)
        table.add_column("Critique", justify="center", width=10)

        for key, info in patterns.items():
            vals     = ", ".join(info["values"][:3])
            if len(info["values"]) > 3:
                vals += f" (+{len(info['values'])-3})"
            critique = "[red]⚠ OUI[/]" if info["critical"] else "[dim]non[/]"
            table.add_row(
                f"{info['emoji']} {info['label']}",
                vals,
                critique,
            )
        console.print(table)
    else:
        console.print("[yellow]  Aucun pattern bancaire détecté.[/]")

    # Extrait du texte
    lines = result["post"]["clean_text"].splitlines()[:6]
    preview = "\n".join(lines)
    if len(result["post"]["clean_text"].splitlines()) > 6:
        preview += "\n[dim]...[/]"
    console.print(Panel(
        preview or "[dim]Texte vide[/]",
        title="[bold]Aperçu du texte extrait[/]",
        border_style="dim",
    ))


def print_summary(all_results: list):
    """Affiche le résumé global après traitement de tous les fichiers."""
    if not RICH_AVAILABLE:
        print("\n=== RÉSUMÉ GLOBAL ===")
        for r in all_results:
            status = "✅" if r["success"] else "❌"
            print(f"  {status} {r['filename']}")
        return

    console.print()
    console.rule("[bold blue]📊 RAPPORT GLOBAL CDM OCR[/]")

    ok    = [r for r in all_results if r["success"]]
    fail  = [r for r in all_results if not r["success"]]
    total_pages = sum(r.get("n_pages", 0) for r in ok)
    avg_conf    = round(sum(r["ocr"]["confidence"] for r in ok) / len(ok), 1) if ok else 0

    summary_table = Table(box=box.SIMPLE_HEAVY, border_style="blue")
    summary_table.add_column("Fichier",      style="bold", width=30)
    summary_table.add_column("Pages",        justify="center", width=7)
    summary_table.add_column("Confiance",    justify="center", width=12)
    summary_table.add_column("Champs CDM",   justify="center", width=12)
    summary_table.add_column("Statut",       justify="center", width=10)

    for r in all_results:
        if r["success"]:
            conf  = r["ocr"]["confidence"]
            color = _conf_color(conf)
            summary_table.add_row(
                r["filename"],
                str(r["n_pages"]),
                f"[{color}]{conf}%[/]",
                str(r["post"]["n_patterns"]),
                "[green]✅ OK[/]",
            )
        else:
            summary_table.add_row(
                r["filename"], "-", "-", "-",
                "[red]❌ ERREUR[/]",
            )

    console.print(summary_table)
    console.print(
        f"\n  [bold]Total :[/] {len(all_results)} fichier(s)  |  "
        f"{total_pages} page(s)  |  "
        f"Confiance moyenne : [{'green' if avg_conf>=80 else 'yellow'}]{avg_conf}%[/]  |  "
        f"[green]{len(ok)} succès[/]  [red]{len(fail)} échec(s)[/]"
    )
    console.print(
        "\n  [dim]Résultats enregistrés dans [bold]output/[/][/]"
    )


def save_results(all_results: list, output_dir: str):
    """Sauvegarde les fichiers de sortie : .txt par doc + rapport_global.json."""
    os.makedirs(output_dir, exist_ok=True)

    for r in all_results:
        if not r["success"]:
            continue
        stem = Path(r["filename"]).stem
        txt_path = os.path.join(output_dir, f"{stem}_result.txt")

        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(f"=== CDM OCR — {r['filename']} ===\n")
            f.write(f"Date       : {r['timestamp']}\n")
            f.write(f"Pages      : {r['n_pages']}\n")
            f.write(f"Confiance  : {r['ocr']['confidence']}%\n")
            f.write(f"Méthode    : {r['ocr']['method']}\n")
            f.write("\n--- CHAMPS BANCAIRES DÉTECTÉS ---\n")
            for key, info in r["post"]["patterns"].items():
                vals = ", ".join(info["values"])
                f.write(f"  {info['emoji']} {info['label']} : {vals}\n")
            f.write("\n--- TEXTE EXTRAIT ---\n")
            f.write(r["post"]["clean_text"])
            f.write("\n")

    # Rapport global JSON
    json_path = os.path.join(output_dir, "rapport_global.json")
    export = []
    for r in all_results:
        entry = {
            "fichier":    r["filename"],
            "succes":     r["success"],
            "timestamp":  r["timestamp"],
            "n_pages":    r.get("n_pages", 0),
            "confiance":  r["ocr"]["confidence"] if r["success"] else None,
            "champs_cdm": {},
        }
        if r["success"]:
            for key, info in r["post"]["patterns"].items():
                entry["champs_cdm"][info["label"]] = info["values"]
        if not r["success"]:
            entry["erreur"] = r.get("error", "Inconnue")
        export.append(entry)

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(export, f, ensure_ascii=False, indent=2)


def _print_plain(filename, result, duration):
    print(f"\n{'='*60}")
    print(f"  Fichier   : {filename}")
    print(f"  Durée     : {duration:.1f}s")
    print(f"  Confiance : {result['ocr']['confidence']}%")
    print(f"  Champs CDM détectés :")
    for key, info in result["post"]["patterns"].items():
        print(f"    {info['emoji']} {info['label']} : {', '.join(info['values'])}")
    print(f"\n  Texte extrait (aperçu) :")
    for line in result["post"]["clean_text"].splitlines()[:5]:
        print(f"    {line}")
    print(f"{'='*60}")
