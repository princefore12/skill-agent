---
name: word-pro-max
description: "Expert en conception, rédaction et design de documents Microsoft Word professionnels (.docx). CRITICAL: ALWAYS use this skill when asked to create a report, a proposal, a memo, a contract, or any Word document."
---

# Word Pro Max - Architecte de Documents Word Haut de Gamme

## Objectif
Éradiquer les documents Word génériques ("Word Slop" : police Calibri par défaut, tableaux bleus à grilles épaisses, titres orphelins) et produire des rapports, propositions commerciales et mémos de niveau **McKinsey / Cabinet de Conseil**.

---

## 1. Moteur de Données Local (Data Engine)
Consulte systématiquement ces fichiers dans `.agent/skills/word-pro-max/` avant de rédiger :
- **`data/design-tokens.json`** : Polices (`Georgia` titres, `Arial` corps), hiérarchie des tailles, marges (`3.0 cm` gauche/droite, `2.5 cm` haut/bas) et palette (`1E3A8A`, `1E293B`, `F8FAFC`, `CC785C`).
- **`references/frameworks.md`** : Les 4 frameworks éditoriaux obligatoires.

---

## 2. Le Workflow Éditorial (Choisir le Bon Framework)
1. **Proposition Commerciale** → **Shipley** + **Copywriting Psychologist** (Focus client, Hot Buttons, Executive Summary orienté ROI avant les détails techniques).
2. **Mémo Exécutif / Décision Stratégique** → **Amazon 6-Pager** (Narration dense en prose structurée, zéros bullet points superficiels, FAQ finale).
3. **Audit / Rapport Stratégique** → **Minto (SCQA)** (BLUF : la recommandation clé dès la page 1, Titres d'Action résumant la conclusion de chaque section).

---

## 3. Règles d'Ingénierie Visuelle (L'Anti-Slop)
- **Interlignage et Rythme** : Interdiction d'utiliser `\n\n` ou des paragraphes vides pour espacer. Utilise `space_after = Pt(6)` et `line_spacing = 1.15`.
- **Contrôle des Orphelines** : Tous les titres (`Heading 1`, `Heading 2`, `Heading 3`) doivent impérativement avoir `paragraph_format.keep_with_next = True`.
- **Marges généreuses** : `3.0 cm` à gauche et à droite pour garder une longueur de ligne lisible (65–75 caractères).

---

## 4. API Python `scripts/docx_builder.py` (OOXML)
Importe et utilise les fonctions de `scripts/docx_builder.py` :
- **`add_executive_cover(doc, title, subtitle, author="", date_str="")`** : Page de garde asymétrique premium + configuration des marges `3.0 cm` + saut de page.
- **`add_callout_box(doc, text, title=None, border_color="1E3A8A", bg_color="F8FAFC")`** : Encadré exécutif à bordure gauche épaisse (3pt) et fond léger (ou `apply_callout_style(cell)` sur une cellule existante).
- **`create_tufte_table(table, header_bg=None, line_color="E2E8F0")`** : Supprime toutes les bordures verticales et conserve uniquement de fines lignes horizontales selon Edward Tufte.
- **`create_kpi_block(doc, metrics)`** ou **`add_kpi_block(doc, number, label, accent_color=(30, 58, 138))`** : Bloc de mégachiffres alignés sans bordures pour les Executive Summaries.

---

## 5. Édition, Commentaires & Suivi des Modifications (OOXML Officiel)
Pour réviser ou annoter un fichier `.docx` existant (contrat, cahier des charges, revue juridique), **n'utilise pas `python-docx`** (consulte [references/ooxml.md](references/ooxml.md) ou [references/docx-js.md](references/docx-js.md) pour la création Node/TS via `docx-js`) :
1. Dépaquette : `python ooxml/scripts/unpack.py <fichier.docx> <dossier_sortie>`
2. Manipule le DOM OOXML proprement avec **`scripts/document.py`** (`Document`, `add_comment`, `reply_to_comment`, `suggest_deletion`, insertion `<w:ins>`/`<w:del>` avec RSID automatique et templates `scripts/templates/*.xml`) et **`scripts/utilities.py`** (`XMLEditor`). *(Prérequis Python optionnel pour ce mode OOXML brut : `pip install defusedxml`.)*
3. Valide contre les schémas XSD et le redlining : `python ooxml/scripts/validate.py <dossier_sortie> --original <fichier.docx>`
4. Rempaquette : `python ooxml/scripts/pack.py <dossier_sortie> <fichier_corrigé.docx>`

---

## 6. Contrôle Qualité Automatisé & Porte Factuelle (`scripts/inspect_docx.py`)
Lance **obligatoirement** ce linter sur tout `.docx` généré avant de le livrer à l'utilisateur :
```bash
python "<chemin_skill>/word-pro-max/scripts/inspect_docx.py" <fichier.docx>
```
Corrige toute alerte de marges, de `\n\n`, de `keep_with_next` manquant ou de bordures verticales avant livraison.
- **Porte Factuelle Pré-Livraison (ECC v2)** : Vérifie que chaque chiffre, KPI, date, nom de client et référence citée dans le document provient exclusivement des données vérifiées ou sources fournies (aucune métrique inventée).
