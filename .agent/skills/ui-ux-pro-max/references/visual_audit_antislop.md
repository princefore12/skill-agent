# Audit Visuel 10 Dimensions & Détecteur d'AI Slop (ECC v2)

Complément à `ui-ux-pro-max` v2.15.0 et `tailwind-design-system`, inspiré du workflow `design-system` et `wcag-audit` d'ECC. À appliquer pour auditer ou noter une interface existante avant livraison.

---

## 1. Grille d'Audit Visuel sur 10 Dimensions (Score `/100`)

Évalue chaque dimension de **0 à 10** (note totale sur **100** ; seuil minimum recommandé avant livraison : **80/100**) :

| # | Dimension | Critère d'Excellence (9–10/10) |
|---|---|---|
| 1 | **Cohérence Chromatique** | Palette sémantique stricte (`primary`, `surface`, `muted`), zéro hex arbitraire, ratio d'accent < 10 % |
| 2 | **Hiérarchie Typographique** | Échelle nette (`H1 > H2 > Body`), max 2 familles, mesure lisible (60–75 ch.), `line-height` 1.5 |
| 3 | **Rythme d'Espacement** | Grille cohérente (4/8px), respiration généreuse, zéro entassement |
| 4 | **Cohérence des Composants** | Même intention = mêmes rayons, bordures, padding et états (`cva`) |
| 5 | **Comportement Responsive** | Zéro scroll horizontal de `320px` à `1440px`, grilles adaptées sur `375px` / `768px` / `1440px` |
| 6 | **Dark Mode & Contraste** | Contraste ≥ `4.5:1` (texte normal) et ≥ `3:1` (large/icônes) vérifié indépendamment en Light et Dark |
| 7 | **Motion & Micro-interactions** | Durées adaptées (`150–300ms`), propriétés GPU (`transform`/`opacity`), `prefers-reduced-motion` respecté |
| 8 | **Accessibilité (WCAG 2.2 AA)** | Focus clavier `:focus-visible` net, labels explicites, cibles tactiles ≥ `44x44px` |
| 9 | **Densité d'Information** | 1 objectif principal par vue/carte, divulgation progressive, zéro mur de texte |
| 10 | **Finition & Polish** | États `Empty`, `Loading` (skeletons), `Error` et `Disabled` tous soignés ; icônes SVG cohérentes |

---

## 2. Détecteur Automatique d'"AI Slop" (Anti-Patterns à Éliminer)

Signale et corrige immédiatement tout motif ci-dessous :
- **Palette cliché générique** : dégradés violets/bleus/indigo interchangeables (`from-indigo-500 via-purple-500 to-pink-500`) sans identité produit.
- **Glassmorphism ou glow gratuit** : `backdrop-blur` + néons colorés sur des tableaux/formulaires métier où la lisibilité prime.
- **Abus d'ombres lourdes** : empilement de `shadow-2xl` baveuses au lieu de bordures fines (`1px solid var(--border)`).
- **Cartes toutes identiques ("Bento Slop")** : grille de 6 cartes avec icône ronde colorée + titre + 2 lignes génériques + pilule décorative vide.
- **Emojis comme icônes UI** : 🚀 🔥 ✨ utilisés dans la navigation ou les boutons au lieu d'icônes vectorielles uniformes (Lucide / Phosphor).
- **Animations gratuites partout** : `animate-bounce`, `animate-pulse` permanents ou révélations au scroll qui ralentissent la lecture.
