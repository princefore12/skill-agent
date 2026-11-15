---
name: zod-validation-expert
description: "Expertise Zod pour la validation de données Full-Stack. CRITICAL: ALWAYS use this skill when creating forms, API endpoints, Server Actions, or handling user input to ensure strict type safety and i18n error handling."
---

# Zod Validation Expert (Pro Max)

## Objectif
Faire de **Zod** la source unique de vérité (**Single Source of Truth**) pour valider, assainir, typer et internationaliser toutes les données traversant l'application (formulaires, API, Server Actions, variables d'environnement).

---

## 1. Architecture Centralisée (`schemas/`)

- Regroupe les schémas par domaine dans `src/schemas/` (ex: `auth.schema.ts`, `order.schema.ts`, `env.ts`) afin de les partager entre Client et Serveur.
- Dérive **toujours** les types TypeScript depuis le schéma via `z.infer<typeof OrderSchema>` ou `z.input<typeof ...>` / `z.output<typeof ...>` (quand `.transform()` est utilisé). Jamais d'interface dupliquée à la main.

---

## 2. Patterns Avancés & Durcissement Sécurité

- **Assainissement systématique des chaînes** : Ajoute `.trim()` et une borne `.max()` (anti-DoS / payloads géants) sur toute chaîne utilisateur.
- **Anti-Mass Assignment** : Utilise `.strict()` sur les schémas d'API pour rejeter toute clé inconnue (`role`, `isAdmin`) au lieu de la laisser passer silencieusement.
- **Unions discriminées (`z.discriminatedUnion`)** : Modélise les formulaires multi-étapes, modes de paiement ou réponses typées sans champs optionnels ambigus.
- **Coercition maîtrisée (`z.coerce`)** : Utilise `z.coerce.number()` et `z.coerce.date()` pour les `Query Params` ou `FormData` (qui arrivent toujours en `string`).
- **Validation croisée (`.superRefine()` / `.refine()`)** : Contrôle la cohérence entre plusieurs champs (ex: confirmation mot de passe, `endDate > startDate`).
- **Branded Types (`.brand<'UserId'>()`)** : Empêche d'inverser deux IDs `string` (`userId` vs `orderId`) à la compilation.

---

## 3. Intégrations Full-Stack

- **Frontend (React Hook Form)** : Utilise `useForm` + `zodResolver(Schema)` (`@hookform/resolvers/zod`). Zéro validation manuelle dans des `useState`.
- **Backend / Next.js Server Actions (`safeAction`)** : Passe chaque entrée dans `schema.safeParse(rawInput)` avant tout accès DB. Retourne des erreurs structurées par champ (`parsed.error.flatten().fieldErrors`).
- **Variables d'environnement (`env.ts`)** : Valide `process.env` au démarrage de l'application (fail-fast) avec Zod pour interdire tout déploiement avec un secret manquant.

---

## 4. Internationalisation (i18n) & Pièges Critiques Zod (v3 vs v4)

- **Vérifier la version (`zod` v3 vs v4)** dans `package.json` avant d'utiliser des options spécifiques d'`errorMap` ou de formats.
- **Ne code pas de phrases d'erreur métier en dur** dans les schémas réutilisables si l'app est multilingue : branche `z.setErrorMap(...)` (ou `zod-i18n-map`) relié aux clés de traduction (`next-intl` / `react-i18next`), ou passe des clés i18n explicites (ex: `validation.email.invalid`).
- **Piège `z.coerce.boolean()`** : En JS, `Boolean("false") === true` et `Boolean("0") === true` ! Pour une checkbox `FormData`, utilise `z.enum(["on"]).optional().transform((v) => v === "on")` ou un prétraitement explicite.
- **Piège chaîne vide `""` avec `.optional()`** : Un `<input>` vide envoie `""` (pas `undefined`), ce qui fait échouer `.email()` ou `.min()`. Gère-le via `.or(z.literal(""))` ou un `.preprocess` / `.transform` dédié.
- **Récursivité (`z.lazy`)** : Déclare explicitement le type TypeScript avant `z.lazy(() => ...)` pour éviter les boucles d'inférence.
- **Mises à jour (`PATCH`) & `.partial()`** : Évite d'appliquer aveuglément `.partial()` sur le schéma de création si des contraintes, valeurs par défaut ou champs immuables diffèrent lors de la mise à jour.

---

## 5. Références Locales & Contrats Avancés (ECC v2)

- **Templates TypeScript prêts à l'emploi** (`env.ts`, `safe-action.ts`, `fr-error-map.ts`, formulaire React Hook Form + Union discriminée, validation upload de fichiers MIME/taille, pagination typée et `z.preprocess`) : Consulte [references/zod_patterns.md](references/zod_patterns.md).

---

## Checklist Pré-Livraison
- [ ] Tous les schémas centralisés dans `schemas/` avec types déduits par `z.infer`
- [ ] Chaînes protégées par `.trim()` + `.max(...)` et payloads API verrouillés par `.strict()`
- [ ] Aucun `if (!body.email)` manuel côté API ou Server Action (`safeParse` utilisé partout)
- [ ] Variables d'environnement validées au boot via `env.ts`
