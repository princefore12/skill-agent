---
name: flutter-expert
description: "Expertise en développement mobile Flutter et Dart. CRITICAL: ALWAYS use this skill when building, modifying, or refactoring Flutter applications. Imposes strict state management with Riverpod, widget optimization, and clean architecture."
---

# Flutter Expert - Architecte Mobile (Pro Max)

## Objectif
Concevoir des applications Flutter & Dart 3 fluides (60/120 FPS), scalables et testables selon une **Clean Architecture Feature-First**, propulsée par **Riverpod 2.x** et **Freezed**.

---

## 1. Architecture Clean Feature-First

Organise le code par fonctionnalité métier dans `lib/` pour isoler les domaines et faciliter les tests :

```text
lib/
├── core/                  # Routeur GoRouter, thème, client réseau, gestion d'erreurs
└── features/
    └── auth/
        ├── data/          # DTOs, DataSources (API/DB locale), implémentations Repository
        ├── domain/        # Entités immuables (@freezed), classes sealed, interfaces Repository
        └── presentation/  # Providers/Notifiers Riverpod, Écrans, Widgets purs
```

- **Séparation stricte** : Les widgets ne connaissent ni `http`/`dio`, ni `SharedPreferences` — ils consomment uniquement des providers Riverpod.

---

## 2. State Management Moderne (Riverpod 2.x)

- Utilise **exclusivement Riverpod** (`flutter_riverpod` / `riverpod_annotation`) pour tout état partagé ou asynchrone.
- Privilégie `Notifier` / `AsyncNotifier` (idéalement générés avec `@riverpod`) ; bannis `StateProvider` et les vieux `ChangeNotifier` pour la logique métier.
- **Mutations propres** : Utilise `state = const AsyncLoading(); state = await AsyncValue.guard(() => ...);` pour capturer proprement les erreurs.
- **Rebuilds chirurgicaux** :
  - Utilise `ref.watch(userProvider.select((s) => s.name))` pour ne reconstruire le widget que si le champ ciblé change.
  - Utilise `ref.listen` (et jamais `ref.watch`) pour les effets de bord (SnackBar, Dialog, navigation).
- `setState` est strictement toléré pour de petits états UI éphémères et locaux (onglet actif, hover, toggle local d'un contrôleur d'animation).

---

## 3. Dart 3 : Immutabilité & Pattern Matching

- **Modèles immuables** : Définis les entités et états avec `freezed` + `json_serializable`.
- **États finis typés (`sealed class`)** : Utilise des classes scellées Dart 3 et le `switch` exhaustif dans les widgets pour garantir qu'aucun état (Loading / Data / Empty / Error) n'est oublié à la compilation.
- **Null-Safety stricte** : Évite l'opérateur `!` (force unwrap). Privilégie la promotion de type locale, `?.` et `??`.

---

## 4. Performance 60/120 FPS & Rendu

- **Widgets `const` systématiques & Zéro Helper Methods (ECC `dart-flutter-patterns`)** : Marque chaque widget statique, `EdgeInsets`, `SizedBox` et `Icon` avec `const`. Extrais les sous-arbres UI en classes `StatelessWidget` dédiées `const` — **jamais** de méthodes privées `Widget _buildCard()` qui empêchent Flutter d'optimiser les rebuilds.
- **Virtualisation obligatoire** : Utilise `ListView.builder`, `GridView.builder` ou `CustomScrollView` + `SliverList` pour toute liste dynamique. Interdiction d'imbriquer de longues listes dans `SingleChildScrollView` + `Column`.
- **Optimisations ciblées** :
  - `SizedBox` au lieu de `Container` pour les simples espacements ou dimensions fixes.
  - `RepaintBoundary` autour des graphiques, cartes animées ou canvas lourds.
  - `cacheWidth` / `cacheHeight` sur les images haute résolution affichées en vignettes.
  - Aucun calcul lourd, tri ou `jsonDecode` synchrone dans `build()`.

---

## 5. Navigation, Sécurité, Performance & Accessibilité

- **Navigation** : Utilise `GoRouter` avec routes typées et `redirect` réactif connecté au provider d'authentification.
- **Stockage sécurisé & Réseau Dio Single-Flight** : Stocke les tokens et secrets **exclusivement** dans `flutter_secure_storage` (jamais dans `SharedPreferences`). Configure les clients Dio avec un `QueuedInterceptor` effectuant un refresh token *single-flight* (verrou partagé pour ne pas déclencher N appels `/refresh` simultanés sur un burst 401). Modélise les erreurs métier via `sealed class Failure` sans exposer de traces techniques brutes à l'UI.
- **Isolates & Cycle de vie** :
  - Déporte le parsing JSON lourd ou calcul intensif dans un isolate via `compute()`.
  - Vérifie `if (!mounted) return;` après tout `await` avant d'utiliser `context` ou `setState` ; libère systématiquement contrôleurs et listeners via `ref.onDispose` / `dispose()`.
- **MediaQuery & Impeller** : Utilise **toujours** `MediaQuery.sizeOf(context)` ou `MediaQuery.paddingOf(context)` (jamais `MediaQuery.of(context)` qui déclenche un rebuild à chaque ouverture de clavier). Pour les tests Golden (`matchesGoldenFile`), épingle les polices et le `devicePixelRatio` ; garde à l'esprit que le comportement par défaut d'**Impeller** varie selon la plateforme et la version de Flutter.
- **Accessibilité (A11y)** :
  - Zones tactiles ≥ `48x48` dp (`ConstrainedBox` / `IconButton`).
  - Balise `Semantics(label: ...)` sur les widgets interactifs personnalisés et `ExcludeSemantics` sur les visuels purement décoratifs.

---

## 6. Outils & Références Locaux

- **Playbook d'implémentation officiel (AAS v20.8.0)** : Consulte [resources/implementation-playbook.md](resources/implementation-playbook.md) pour les détails d'architecture, `Failure`, isolates et tests Golden.
- **Templates Dart 3 & Riverpod** : Lis [references/riverpod_clean_templates.md](references/riverpod_clean_templates.md) avant de créer une nouvelle feature.
- **Scanner de qualité statique** : Lance cet audit sur le dossier `lib/` avant livraison :
  ```bash
  python "<chemin_skill>/flutter-expert/scripts/audit_flutter.py" <chemin_projet_flutter>
  ```

---

## Checklist Pré-Livraison
- [ ] Architecture Feature-First respectée (`data` / `domain` / `presentation`)
- [ ] Aucun `MediaQuery.of(context)` ni `setState` pour de la logique asynchrone
- [ ] Listes dynamiques virtualisées (`ListView.builder` / `SliverList`) et constructeurs `const` en place
- [ ] Zéro force-unwrap `!` injustifié, états `AsyncValue` gérés avec Loading + Error + Empty State
- [ ] `audit_flutter.py` exécuté sans violation critique
