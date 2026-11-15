---
name: presentation-pro
description: "Expert en création de présentations et de Pitch Decks. CRITICAL: ALWAYS use this skill when asked to create a presentation, a slide deck, a PowerPoint, or a Pitch. Generates BOTH highly visual, animated native .pptx files AND interactive 3D Web presentations."
---

# Presentation Pro - Architecte de Présentations Haut de Gamme (Pro Max)

## Objectif
Créer des présentations de niveau **"Agence de Design / McKinsey"** et des Pitchs persuasifs fondés sur la psychologie cognitive.
Lors de toute création de deck, génère systématiquement **DEUX livrables** :
1. Un fichier **`.pptx` (Microsoft PowerPoint)** natif avec graphiques Tufte et transitions fluides.
2. Un fichier **`.html` (`presentation_show.html`)** Web interactive plein écran avec effets 3D et révélation au scroll.

---

## 1. Moteur de Données Local (Data Engine)
Consulte impérativement ces fichiers dans `.agent/skills/presentation-pro/` avant de générer les slides :
- **`data/design-tokens.json`** : Canvas 16:9 (`1920x1080 px` = `960x540 pt`, ratio `0.5`), palette (`Black #161A22`, `Navy #071A3C`, `Graphite #454E63`, `High #00A1FF`, `Gray-Dark #A8B1C7`), typographie `Arial` (-1% letter spacing).
- **`data/layout-matrix.yaml`** : Grilles McKinsey validées (éviter les placements aléatoires).
- **`references/`** : Guides `color-palette.md`, `layouts.md`, `rules.md`, `charts/runtime-chart-rules.md` et `playbooks/`.

---

## 2. Psychologie de la Persuasion (Andy Raskin + Minto "So What?")
Applique l'arc narratif du **Strategic Narrative** :
1. **The Shift** : Nommer le changement indéniable sur le marché du client.
2. **Winners & Losers** : Montrer l'écart grandissant entre ceux qui s'adaptent et ceux qui subissent.
3. **The Promised Land** : Décrire l'état futur idéal (sans vendre le produit tout de suite).
4. **Magic Gifts** : Présenter les capacités différenciantes nécessaires pour y parvenir.
5. **Evidence & Action Titles** : Chaque titre de slide doit énoncer la **conclusion** ("So What?"), jamais un libellé mou ("Résultats Q3" → *"Nos revenus ont bondi de 42 % grâce à l'automatisation"*).

---

## 3. Règles Visuelles & Dataviz (Edward Tufte)
- **Luxe et Respiration** : Whitespace généreux, zéro cadre décoratif superflu, **zéro ombre portée noire** (`shadows: none`).
- **Data-Ink Ratio maximal** : Pour les graphiques natifs PowerPoint, importe **`scripts/generate_chart_pptx.py`** (`add_tufte_column_chart` et `add_tufte_bar_chart`) :
  - `has_major_gridlines = False` et `has_legend = False` (étiquettes de données directes).
  - Barres neutres en gris (`#A8B1C7`) et **une seule couleur d'accentuation (`#00A1FF`)** sur la donnée gagnante/clé.
- **Transitions XML** : Utilise `ooxml/scripts/unpack.py` et `pack.py` pour injecter des transitions natives (`<p:fade/>`, `<p:push/>`).

---

## 4. Arsenal Technique & Linters QA (`scripts/`)
- **Graphiques Tufte natifs** : `scripts/generate_chart_pptx.py` (`add_tufte_column_chart`, `add_tufte_bar_chart`).
- **Génération & Assets** : `scripts/html2pptx.js`, `scripts/generate_icons.py` (Phosphor Light), `scripts/przntperfect/` (templates canoniques), `ooxml/scripts/unpack.py` & `pack.py`.
- **QA & Linting OBLIGATOIRE** :
  ```bash
  python "<chemin_skill>/presentation-pro/scripts/inspect_pptx.py" <fichier.pptx>
  ```
  Complète par `scripts/visual_qa.py` ou `scripts/thumbnail.py` pour inspecter visuellement les slides et corriger tout chevauchement ou débordement avant livraison.

---

## Processus d'Exécution Strict
1. **Initialisation** : Lis `data/design-tokens.json` et `data/layout-matrix.yaml`.
2. **Narration** : Structure le deck selon Andy Raskin avec des Action Titles ("So What?").
3. **Création PPTX** : Génère le `.pptx` avec `python-pptx` et `scripts/generate_chart_pptx.py`.
4. **Validation QA & Contraste (ECC v2)** : Exécute **obligatoirement** `python scripts/inspect_pptx.py <fichier.pptx>`, vérifie le contraste WCAG AA (`≥ 4.5:1` texte/fond), la règle de respiration (`≥ 30 %` d'espace blanc et `≤ 6` points par slide) et corrige toute alerte.
5. **Création Web 3D** : Génère `presentation_show.html` autonome (scroll snap, IntersectionObserver, Tilt 3D).
6. **Livraison** : Remets les deux fichiers (`.pptx` + `.html`) avec un résumé du storytelling.
