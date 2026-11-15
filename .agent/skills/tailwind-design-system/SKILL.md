---
name: tailwind-design-system
description: "Expertise UI/CSS avec Tailwind. CRITICAL: ALWAYS use this skill when styling frontend interfaces, writing Tailwind CSS classes, or building React/Next.js UI components. This ensures clean, maintainable, and token-based component architectures without bloated CSS files."
---

# Tailwind Design System - Architecte UI (Pro Max)

## Objectif
Construire des interfaces cohérentes, accessibles et évolutives grâce à une architecture **Token-First**, des primitives typées avec **`cva` + `cn()`** et un bannissement total du CSS spaghetti et des couleurs codées en dur.

---

## 1. Architecture des Composants & Primitives (`cva` + `cn()`)

- **Interdiction de `@apply`** dans le CSS global pour fabriquer des composants (`.btn-primary`, `.card`). `@apply` est toléré uniquement sur les balises de base (`body`, `h1..h4`) dans `@layer base`.
- **Utilitaire `cn()` obligatoire** : Fusionne toujours `clsx` et `tailwind-merge` pour résoudre les conflits de classes passées via `className`.
- **Variantes via `class-variance-authority` (`cva`)** : Chaque composant réutilisable (`Button`, `Badge`, `Card`, `Input`) définit explicitement ses variantes (`variant`, `size`) plutôt que d'empiler des ternaires illisibles dans le JSX.

---

## 2. Design Tokens Sémantiques (Light & Dark Native)

- **Zéro valeur hexadécimale arbitraire** (`bg-[#2563EB]`, `text-[#64748b]`) dans les composants.
- Déclare des variables CSS sémantiques dans `:root` et `.dark` :
  - Surfaces : `--background`, `--surface`, `--muted`
  - Textes : `--foreground`, `--muted-foreground`
  - Actions & Bordures : `--primary`, `--primary-foreground`, `--destructive`, `--border`, `--ring`
- **Compatibilité Tailwind v3 / v4** :
  - *Tailwind v3* : Mappe les variables dans `tailwind.config.ts` sous `theme.extend.colors`.
  - *Tailwind v4* : Déclare les tokens directement dans CSS via `@theme inline { --color-primary: var(--primary); }`.

---

## 3. Ordre Canonique des Classes & Lisibilité

Organise les classes utilitaires dans cet ordre constant (compatible `prettier-plugin-tailwindcss`) :

`Layout (flex/grid/position)` → `Sizing (w/h/min/max)` → `Spacing (p/m/gap)` → `Typography (text/font/leading)` → `Visual (bg/border/rounded/shadow)` → `Interactive (hover/focus-visible/disabled/transition)` → `Responsive & Dark (md:/dark:)`

- **Seuil de découpage** : Si un élément dépasse **15 à 20 classes**, extrais-le en sous-composant ou déplace ses styles dans un variant `cva`.

---

## 4. Accessibilité (A11y), Composition & Micro-Interactions

- **Focus clavier visible obligatoire** : Tout bouton, lien ou champ personnalisé doit inclure `focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2`.
- **Composition polymorphe & Formulaire A11y** :
  - Utilise `@radix-ui/react-slot` (`asChild`) avec `type="button"` explicite par défaut. **Attention** : sur un `<Link>` rendu via `asChild`, l'attribut HTML `disabled` ne bloque pas la navigation (`aria-disabled` + blocage du clic requis).
  - Privilégie les *Compound Components* (`CardHeader`..`CardFooter`) et lie les champs d'entrée aux erreurs via `useId()`, fusion de `aria-describedby` et `role="alert"`.
- **Contraste Light/Dark & SSR** : Mesure le contraste en mode **Light ET Dark** et préviens le flash de thème au rendu SSR (FOUC/hydration).
- **Respect du mouvement réduit** : Ajoute `motion-reduce:transition-none motion-reduce:animate-none` sur les animations non triviales (`animate-*`, `duration-500+`).
- **Détection Anti-Slop (ECC v2)** :
  - Éradique les dégradés violets/bleus/indigo clichés (`from-indigo-* to-purple-*`), les lueurs néon gratuites et les `shadow-2xl` baveuses ; privilégie des bordures nettes (`border border-border`) et l'espacement structuré.
  - Évalue l'interface sur la grille 10 dimensions de `../ui-ux-pro-max/references/visual_audit_antislop.md`.

---

## 5. Outils & Références Locaux

- **Playbook d'implémentation complet (AAS v20.8.0)** : Consulte [resources/implementation-playbook.md](resources/implementation-playbook.md) pour les tokens `hsl(var(--primary) / <alpha-value>)`, `Slot`, `useId()` et Compound Components.
- **Primitives prêtes à copier** (`cn.ts`, `Button.tsx`, `Card.tsx`, tokens CSS) : Consulte [references/component_primitives.md](references/component_primitives.md).
- **Scanner de conformité Tailwind** : Audite les fichiers `.tsx`, `.jsx`, `.html`, `.css` avant livraison :
  ```bash
  python "<chemin_skill>/tailwind-design-system/scripts/audit_tailwind.py" <chemin_projet>
  ```

---

## Checklist Pré-Livraison
- [ ] `clsx` et `tailwind-merge` installés et centralisés dans `lib/utils.ts` (`cn`)
- [ ] Aucun hex arbitraire ni `@apply` composant dans le code UI
- [ ] Tous les éléments interactifs possèdent `focus-visible:ring-*` et états `disabled:`
- [ ] `audit_tailwind.py` exécuté sans dérive critique
