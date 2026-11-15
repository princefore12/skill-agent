---
name: vibe-code-cleanup
description: "Expert en Clean Code et Refactoring. CRITICAL: ALWAYS use this skill when the user asks to clean, refactor, reorganize, or fix the structure of an existing codebase or specific files."
---

# Vibe Code Cleanup - Maître Artisan Refactoring (Pro Max)

## Objectif
Transformer du code rapide ou surchargé ("vibe code") en une base modulaire, typée, lisible et maintenable **sans jamais altérer le comportement fonctionnel**.

---

## 1. Seuils Quantitatifs Stricts

Respecte ces bornes sur tout fichier refactorisé :

| Métrique | Seuil Cible | Action si Dépassé |
|---|---|---|
| **Complexité cyclomatique** | `≤ 10` | Extraire des sous-fonctions ou tables de correspondance (`Map` / `dict`) |
| **Longueur d'une fonction** | `≤ 40 lignes` | Découper par responsabilité unique (Single Responsibility) |
| **Longueur d'un composant UI** | `≤ 120 lignes` | Séparer vue (Dumb Component), hook métier et sous-composants |
| **Paramètres de fonction** | `≤ 3` | Regrouper dans un objet d'options typé (`params` / `dataclass`) |
| **Profondeur d'imbrication** | `≤ 3 niveaux` | Appliquer des **Guard Clauses** (`return` / `throw` anticipés) |
| **Longueur d'un fichier** | `≤ 250 lignes` | Scinder par module ou feature |

---

## 2. Découpage Architectural (Frontend & Backend)

### React / Next.js / TypeScript
- **Composants "Dumb" (`components/`)** : Un composant ne contient que du JSX et des callbacks simples. Zéro `fetch()`, zéro algorithme complexe dans le rendu.
- **Custom Hooks (`hooks/use*.ts`)** : Extrais tout couple `useState` + `useEffect` + appels API dans un hook dédié (ex: `useOrderFilters.ts`).
- **Fonctions pures (`utils/` ou `lib/`)** : Extrais les calculs, formatages et tris dans des fonctions pures testables unitairement.
- **Typage strict** : Remplace tous les `: any` et `as any` par de vraies interfaces, génériques ou schémas Zod (`z.infer`).

### Python / Backend
- Remplace les longs `if / elif / elif` par des dictionnaires de dispatch ou du polymorphisme.
- Remplace les chaînes de dictionnaires non typés par des `dataclass` / `TypedDict` / modèles Pydantic.

---

## 3. Nettoyage de Surface, Anti-Sur-Ingénierie & Ordre des Imports

- **Élimination des abstractions spéculatives (`code-simplifier` ECC)** : Supprime les interfaces, classes de base ou wrappers créés "au cas où" pour un seul appelant ; fusionne les helpers triviaux d'une ligne qui nuisent à la lecture directe.
- **Code mort** : Supprime les imports inutilisés, variables non lues, fonctions jamais appelées et blocs de code commentés.
- **Debug oublié** : Supprime `console.log`, `console.debug`, `debugger`, `print(` (conserve uniquement les loggers structurés et `console.error` capturés).
- **Ordre canonique des imports** :
  1. Bibliothèques externes (`react`, `next`, `zod`, `fastapi`, etc.)
  2. Composants internes / modules applicatifs
  3. Hooks / Contextes / Services
  4. Utilitaires / Types / Schémas
  5. Feuilles de styles et assets

---

## 4. Protocole de Refactoring Sans Régression ("Chirurgie, pas démolition")

1. **Mesurer avant de toucher & Pre-Report Gate** : Exécute `code_smell_scanner.py` sur la cible. N'applique que des corrections justifiées (> 80 % de certitude, mode concret de complexité/duplication ; zéro réécriture stylistique gratuite).
2. **Périmètre protégé (Ce qu'il NE faut PAS nettoyer)** :
   - **Slugs de routes publiques** et URLs exposées (risque de 404/SEO cassé).
   - **Contrats d'API** et formes de payloads consommés en externe.
   - **Schémas DB / migrations / Prisma** sans plan de migration dédié.
   - **Logique d'authentification/autorisation** et garde-fous de sécurité.
   - **Configurations d'intégrations tierces** (webhooks, SDKs externes).
3. **Audit `.env` sécurisé** : Croise les appels `process.env.*` avec `.env.example` pour repérer les variables non documentées ou orphelines — **sans jamais lire ni afficher les valeurs de `.env` / `.env.local`**.
4. **Refactoriser par petits lots & Valider** : Guard clauses → Suppression d'abstractions spéculatives → Extraction de helpers/hooks → Typage strict → Nettoyage des imports. Valide **chaque lot** via `verification-tdd-loop` (`tsc` → `eslint --max-warnings 0` → `build` → `test`, ou `ruff`/`pytest` en Python) + `code_smell_scanner.py`, fais relire par `code-reviewer`, et **annule immédiatement (`revert`)** le lot s'il casse une vérification.

---

## 5. Outil d'Audit Local

```bash
python "<chemin_skill>/vibe-code-cleanup/scripts/code_smell_scanner.py" <chemin_projet_ou_fichier>
```

---

## Checklist Pré-Livraison
- [ ] Zéro `console.log` / `debugger` / `print(` résiduel ni code commenté
- [ ] Aucun `: any` non justifié ni imbrication > 3 niveaux
- [ ] Composants UI < 120 lignes (logique extraite en `hooks/` et `utils/`)
- [ ] Comportement fonctionnel strictement préservé et validé par les tests/build
