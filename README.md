# OCR Pipeline DEMO — Tesseract 5

Extraction de texte locale et conforme Loi n° 05-20 depuis des fichiers PDF, DOCX et images.

## Prérequis système

```bash
# Ubuntu / Debian
sudo apt-get install tesseract-ocr tesseract-ocr-fra tesseract-ocr-ara poppler-utils
```


## Installation Python

```bash
pip install -r requirements.txt
```

## Utilisation

```bash
# Traiter tous les fichiers du dossier input/
python main.py

# Traiter un fichier spécifique
python main.py releve_compte.pdf

# Traiter plusieurs fichiers
python main.py doc1.pdf doc2.png formulaire.docx
```

## Structure du projet

```
cdm-ocr-demo/
├── input/          ← Déposer les fichiers à traiter ici
├── output/         ← Résultats générés automatiquement
│   ├── *_result.txt        (texte extrait par document)
│   └── rapport_global.json (synthèse tous documents)
├── src/
│   ├── converter.py        (PDF/DOCX/Image → PIL Images)
│   ├── ocr_engine.py       (Tesseract LSTM + prétraitement)
│   ├── postprocessor.py    (nettoyage + patterns CDM)
│   └── reporter.py         (affichage console + sauvegarde)
├── main.py         ← Point d'entrée
└── requirements.txt
```

## Formats supportés

| Format | Traitement |
|--------|-----------|
| PDF    | Conversion page par page (300 DPI) via pdf2image |
| DOCX   | Extraction directe du texte vectoriel (précision 99%) |
| PNG / JPG / TIFF / BMP | OCR Tesseract directement |

## Champs bancaires détectés automatiquement

| Champ | Pattern | Critique |
|-------|---------|---------|
| IBAN Marocain | MA + 26 chiffres | ✅ Oui |
| RIB | Format bancaire marocain | ✅ Oui |
| CIN | 1-2 lettres + 5-6 chiffres | ✅ Oui |
| Montant (DH/MAD) | Nombre + devise | ✅ Oui |
| Date | JJ/MM/AAAA et variantes | Non |
| Email | Standard RFC | Non |
| Téléphone Maroc | +212 / 06 / 07 | Non |

## Exemple de sortie console

```
╔══════════════════════════════════════════════════════════════╗
║   releve_compte.pdf  —  3 page(s)  —  Confiance : 94.3%    ║
╚══════════════════════════════════════════════════════════════╝

  Champs bancaires détectés :
  🏦 IBAN Marocain  : MA76 2011 5000 0012 3456 7890 1
  💰 Montant (DH)   : 15 430,00 DH
  📅 Date           : 01/03/2025
  🪪 CIN            : AB123456
```

## Conformité réglementaire

- ✅ 100% local — aucune donnée ne quitte l'infrastructure CDM
- ✅ Conforme Loi n° 05-20 (données C3/C4 sur territoire national)
- ✅ Licence Apache 2.0 — usage commercial bancaire autorisé
- ✅ Audit trail : chaque extraction est horodatée et sauvegardée
