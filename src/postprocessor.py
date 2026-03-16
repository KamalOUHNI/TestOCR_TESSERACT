"""
postprocessor.py — Nettoyage du texte OCR et détection de patterns CDM.
"""

import re


# ── Patterns bancaires marocains ─────────────────────────────────────────────
PATTERNS = {
    "IBAN": {
        "regex":   r"\bMA\d{2}[\s]?\d{3}[\s]?\d{6}[\s]?\d{11}\b",
        "label":   "IBAN Marocain",
        "emoji":   "🏦",
        "critical": True,
    },
    "RIB": {
        "regex":   r"\b\d{3}[\s\-]?\d{6}[\s\-]?\d{11}[\s\-]?\d{2}\b",
        "label":   "RIB",
        "emoji":   "💳",
        "critical": True,
    },
    "CIN": {
        "regex":   r"\b[A-Z]{1,2}\d{5,6}\b",
        "label":   "CIN",
        "emoji":   "🪪",
        "critical": True,
    },
    "DATE": {
        "regex":   r"\b(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4}|\d{4}[\/\-\.]\d{1,2}[\/\-\.]\d{1,2})\b",
        "label":   "Date",
        "emoji":   "📅",
        "critical": False,
    },
    "MONTANT_DH": {
        "regex":   r"\b\d{1,3}(?:[\s.,]\d{3})*(?:[.,]\d{2})?\s*(?:DH|MAD|Dhs?)\b",
        "label":   "Montant (DH)",
        "emoji":   "💰",
        "critical": True,
    },
    "MONTANT_NUM": {
        "regex":   r"\b\d{1,3}(?:\s\d{3})+(?:[.,]\d{2})?\b",
        "label":   "Montant numérique",
        "emoji":   "🔢",
        "critical": False,
    },
    "EMAIL": {
        "regex":   r"\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b",
        "label":   "Email",
        "emoji":   "📧",
        "critical": False,
    },
    "TEL": {
        "regex":   r"\b(?:\+212|0)[\s\-]?[5-7]\d{1}[\s\-]?\d{2}[\s\-]?\d{2}[\s\-]?\d{2}\b",
        "label":   "Téléphone Maroc",
        "emoji":   "📞",
        "critical": False,
    },
}


def clean_text(raw_text: str) -> str:
    """
    Nettoyage basique du texte OCR :
    - Suppression des lignes vides multiples
    - Normalisation des espaces
    - Suppression des artefacts de numérisation courants
    """
    # Normaliser les espaces multiples
    text = re.sub(r"[ \t]+", " ", raw_text)
    # Supprimer les lignes ne contenant que des symboles parasites
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        # Garder uniquement si la ligne contient au moins 2 caractères alphanumériques
        alnum_count = sum(1 for c in stripped if c.isalnum())
        if alnum_count >= 2:
            lines.append(stripped)
    # Réduire les sauts de ligne multiples
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def detect_patterns(text: str) -> dict:
    """
    Détecte les patterns bancaires CDM dans le texte extrait.
    Retourne un dict {type_pattern: [valeurs trouvées]}.
    """
    found = {}
    for key, cfg in PATTERNS.items():
        matches = re.findall(cfg["regex"], text, re.IGNORECASE)
        # Dédupliquer et nettoyer
        unique = list(dict.fromkeys(m.strip() for m in matches if m.strip()))
        if unique:
            found[key] = {
                "label":    cfg["label"],
                "emoji":    cfg["emoji"],
                "values":   unique,
                "critical": cfg["critical"],
            }
    return found


def process(raw_text: str) -> dict:
    """Point d'entrée principal du post-processeur."""
    cleaned  = clean_text(raw_text)
    patterns = detect_patterns(cleaned)
    critical_found = [k for k, v in patterns.items() if v["critical"]]
    return {
        "clean_text":      cleaned,
        "patterns":        patterns,
        "critical_fields": critical_found,
        "n_patterns":      len(patterns),
    }
