---
name: verification-tdd-loop
description: "Discipline TDD (Red-Green-Refactor) et boucle de vérification déterministe pré-livraison (Build, Types, Lint, Tests >= 80%, Sécurité, Diff). CRITICAL: ALWAYS use this skill before implémenter une nouvelle logique métier ou avant de déclarer une tâche terminée."
---

# Verification & TDD Loop (Pro Max)

## Objectif
Garantir zéro régression et zéro "ça devrait marcher" en imposant **deux boucles strictes** inspirées des standards ECC :
1. **Pendant le code** : Développement piloté par les tests (**Red → Green → Refactor**).
2. **Avant livraison / commit** : **Boucle de Vérification en 6 Portes** (Build → Types → Lint → Tests → Sécurité → Diff).

---

## 1. Cycle TDD Obligatoire (Red → Green → Refactor)

1. **RED — Écrire le test qui échoue d'abord** :
   - Définis le comportement attendu (cas nominal + cas limites + erreurs) dans un test avant d'écrire le code applicatif.
   - Exécute le test et **vérifie qu'il échoue pour la bonne raison** (comportement absent, pas erreur de syntaxe).
2. **GREEN — Implémentation minimale** :
   - Écris uniquement le code nécessaire pour faire passer le test au vert. Pas de sur-ingénierie.
3. **REFACTOR — Nettoyage sous filet de sécurité** :
   - Extrais la duplication, améliore le nommage et vérifie que les tests restent verts après chaque refactorisation.
4. **Couverture cible** : **≥ 80 %** sur la logique métier critique (paiement, auth, permissions, calculs).

---

## 2. Boucle de Vérification Pré-Livraison (6 Portes)

Ne déclare **jamais** une tâche terminée sans avoir validé ces 6 portes séquentiellement :

| Porte | Vérification | Critère de Passage |
|---|---|---|
| **1. Build / Compile** | `npm run build` / `python manage.py check` / `flutter build` | Exit code `0`, zéro avertissement bloquant |
| **2. Typage Statique** | `npx tsc --noEmit` / `mypy` / `dart analyze` | `0` erreur de type, zéro nouveau `: any` injustifié |
| **3. Linter & Style** | `eslint` / `ruff check` / `flutter analyze` | `0` erreur de lint sur les fichiers modifiés |
| **4. Tests & Couverture** | `vitest` / `jest` / `pytest` / `flutter test` | `100 %` des tests passent (zéro `.skip`/`.only` oublié) |
| **5. Sécurité & Qualité** | `security_scanner.py`, `agent_shield_scan.py`, `npm audit`/`pip-audit` | `0` faille critique/haute ni secret exposé |
| **6. Revue du Diff** | `git diff --stat` + délégation au sous-agent `code-reviewer` | Aucun debug (`console.log`, `print`), aucun code hors périmètre |

---

## 3. Outil Local : `scripts/verify_gate.py`

Détecte automatiquement la stack du projet (`Node/TS`, `Python/Django`, `Flutter`) et prépare ou exécute les contrôles sans `shell=True` :

```bash
# Aperçu des contrôles détectés (sans exécuter)
python "<chemin_skill>/verification-tdd-loop/scripts/verify_gate.py" <chemin_projet> --dry-run

# Exécution réelle des vérifications disponibles
python "<chemin_skill>/verification-tdd-loop/scripts/verify_gate.py" <chemin_projet> --run
```

---

## 4. Références Locales

- **Matrices de commandes par stack & règles de mocking** : Consulte [references/tdd_and_verification.md](references/tdd_and_verification.md).

---

## Checklist Pré-Livraison
- [ ] Nouveaux comportements couverts par tests écrits avant ou avec le code (cas nominaux + erreurs)
- [ ] Build, types, lint et suite de tests exécutés **après la dernière modification** et observés au vert
- [ ] Aucun `.only`, `skip` silencieux, `console.log` ou secret dans le `git diff`
- [ ] Délégation à `build-error-resolver` en cas d'échec de build/types ou à `code-reviewer` avant livraison finale
