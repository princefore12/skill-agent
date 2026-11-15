---
name: playwright-skill
description: "Expert en Tests Automatisés E2E (End-to-End) avec Playwright. CRITICAL: ALWAYS use this skill when creating or modifying automated browser tests, integration tests, or QA scripts to ensure reliable Page Object Model architecture."
---

# Playwright Expert - Architecte QA E2E (Pro Max)

## Objectif
Construire des suites de tests End-to-End rapides, déterministes et résistantes aux refontes visuelles grâce au **Page Object Model (POM)**, aux **Custom Fixtures**, à l'isolation réseau et aux sélecteurs accessibles.

---

## 1. Architecture POM + Custom Fixtures

Sépare strictement les sélecteurs, les fixtures et les scénarios :

```text
e2e/
├── fixtures/
│   └── test-fixtures.ts     # Injection des Page Objects + auth storageState
├── pages/
│   ├── base.page.ts         # Helpers partagés (navigation, toast, attente réponse)
│   └── login.page.ts        # Locators et actions métier d'un écran
├── tests/
│   ├── auth.setup.ts        # Génère .auth/user.json une seule fois avant la suite
│   └── checkout.spec.ts     # Scénarios lisibles sans aucun sélecteur brut
└── playwright.config.ts     # trace: 'on-first-retry', screenshot: 'only-on-failure'
```

- **Règle d'or** : Aucun sélecteur CSS ou locator dans `*.spec.ts` (ou `test_*.py`). Les fichiers de tests n'appellent que des méthodes sémantiques (`await loginPage.signIn(...)`) et des assertions.

---

## 2. Hiérarchie Stricte des Sélecteurs

Cible les éléments comme le ferait un utilisateur réel ou un lecteur d'écran :

1. **`getByRole()`** *(Priorité 1)* : `page.getByRole('button', { name: 'Créer le compte' })`
2. **`getByLabel()`** *(Priorité 2)* : `page.getByLabel('Adresse email')`
3. **`getByPlaceholder()`** *(Priorité 3)* : uniquement si aucun `<label>` n'est disponible
4. **`getByText()`** *(Priorité 4)* : contenu textuel non interactif (`{ exact: true }` si ambigu)
5. **`getByTestId()`** *(Dernier recours)* : `data-testid` pour composants complexes sans rôle clair

- **Bannissement absolu** : Zéro XPath fragile, zéro sélecteur CSS couplé au style (`.btn-blue > div:nth-child(2)`).

---

## 3. Assertions Web-First & Zéro `waitForTimeout`

- **Assertions auto-retrying** : Utilise toujours `await expect(locator).toBeVisible()`, `.toHaveText(...)`, `.toHaveURL(...)`.
- **Interdiction de `page.waitForTimeout(...)`** : N'attends jamais un délai fixe arbitraire. Synchronise les tests sur des événements réels :
  - `await expect(page.getByRole('status')).toContainText('Enregistré')`
  - `await Promise.all([page.waitForResponse(r => r.url().includes('/api/orders') && r.ok()), submitBtn.click()])`
  - `await page.waitForURL('**/dashboard')`

---

## 4. Authentification (`storageState`), Mocking Réseau & A11y

- **Auth ultra-rapide via `storageState`** : Ne repasse pas par le formulaire de connexion dans chaque test. Exécute un projet `setup` (`auth.setup.ts`) qui sauvegarde l'état dans `playwright/.auth/user.json` (à ajouter dans `.gitignore`), puis réutilise-le dans `playwright.config.ts`.
- **Mocking réseau déterministe (`page.route`)** : Intercepte les APIs tierces lentes ou les cas d'erreur (500, timeout, mode hors-ligne) avec `await page.route('**/api/payments', route => route.fulfill({ status: 500, json: { error: 'Gateway down' } }))`.
- **Audit Accessibilité intégré** : Intègre `@axe-core/playwright` (`new AxeBuilder({ page }).analyze()`) sur les écrans critiques pour bloquer les régressions WCAG.
- **Gestion du Flakiness & Régression Multi-Viewports (ECC v2)** :
  - Rejoue tout test intermittent avec `npx playwright test --repeat-each=10` pour diagnostiquer les race conditions.
  - Mets en quarantaine documentée via `test.fixme(true, 'Flaky: <cause>')` (jamais de suppression silencieuse ni `waitForTimeout`).
  - Vérifie les écrans critiques sur `375px` (mobile), `768px` (tablette) et `1440px` (desktop), et délègue l'exécution/stabilisation de suite au sous-agent `e2e-runner`.

---

## 5. Architecture Double Mode : Suite POM vs Exécution Ad-Hoc

- **Mode 1 — Suite E2E Structurée (POM + Fixtures)** :
  - **TypeScript (`.ts`)** par défaut pour les projets Web/Node/Next.js (`npx playwright test`).
  - **Python (`pytest-playwright`)** pour les stacks Django/FastAPI : utilise `expect(locator).to_be_visible()` avec `playwright.sync_api` et des fixtures `@pytest.fixture` dans `conftest.py`.
- **Mode 2 — Vérification Ad-Hoc Rapide (`run.js` + `lib/helpers.js`)** :
  - Pour des vérifications ponctuelles sur un serveur local déjà lancé, utilise l'exécuteur universel `node run.js` accompagné des helpers intégrés (`detectDevServers()` dans [lib/helpers.js](lib/helpers.js)) et de la référence [API_REFERENCE.md](API_REFERENCE.md).
- **Sécurité & Hygiène strictes** :
  - **Ne jamais** injecter d'en-têtes secrets (`PW_EXTRA_HEADERS`, tokens, cookies sensibles) vers une page qui charge des ressources tierces non maîtrisées (risque de fuite cross-origin).
  - Supprime systématiquement les scripts temporaires et traces générés dans `/tmp` après validation.

---

## 6. Outils & Références Locaux

- **Référence API & Helpers Ad-Hoc (AAS v20.8.0)** : Consulte [API_REFERENCE.md](API_REFERENCE.md), [run.js](run.js) et [lib/helpers.js](lib/helpers.js).
- **Templates complets POM (TS & Python)** : Consulte [references/pom_templates.md](references/pom_templates.md).
- **Générateur de structure POM** : Initialise instantanément une suite prête à l'emploi :
  ```bash
  python "<chemin_skill>/playwright-skill/scripts/scaffold_pom.py" <dossier_cible> --lang ts
  # ou en Python :
  python "<chemin_skill>/playwright-skill/scripts/scaffold_pom.py" <dossier_cible> --lang py
  ```

---

## Checklist Pré-Livraison
- [ ] Aucun locator brut dans `tests/` (tout est encapsulé dans `pages/`)
- [ ] Zéro `waitForTimeout` ni sélecteur XPath/CSS fragile
- [ ] `storageState` configuré pour éviter les logins répétitifs
- [ ] `trace: 'on-first-retry'`, `screenshot: 'only-on-failure'` et `video: 'retain-on-failure'` activés
