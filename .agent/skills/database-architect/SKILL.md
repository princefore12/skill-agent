---
name: database-architect
description: "Expertise modélisation SQL/PostgreSQL, indexation, migrations sans downtime, optimisation des requêtes ORM (Django/Prisma) et sécurité RLS. CRITICAL: ALWAYS use this skill when designing database schemas, writing migrations, or optimizing slow queries."
---

# Database Architect - PostgreSQL & ORM Performance (Pro Max)

## Objectif
Concevoir des schémas relationnels intègres, des index chirurgicaux et des migrations **zéro-downtime** capables de tenir la charge sans verrouiller la production ni perdre de précision financière.

---

## 1. Modélisation & Types Stricts (PostgreSQL)

- **Montants financiers** : Utilise **exclusivement** `NUMERIC(12, 2)` / `DecimalField` (ou des entiers en centimes `BIGINT` / `BigIntegerField`). **Interdiction absolue** de `FLOAT` / `REAL` / `FloatField` pour l'argent.
- **Horodatage** : Toujours `TIMESTAMPTZ` (avec fuseau horaire UTC), jamais `TIMESTAMP` naïf.
- **Identifiants** : `BIGINT GENERATED ALWAYS AS IDENTITY` pour les clés internes performantes ; `UUID` (idéalement UUIDv7 ordonné) pour les IDs exposés dans les URLs/APIs (anti-énumération).
- **Contraintes côté DB** : Ne repose jamais uniquement sur le frontend ou le serializer. Pose des `NOT NULL`, `CHECK` (`price >= 0`), `UNIQUE` et `FOREIGN KEY` directement en base.

---

## 2. Stratégie d'Indexation

- **Clés étrangères** : Indexe systématiquement chaque colonne `*_id` utilisée en jointure ou filtre (`db_index=True` ou `CREATE INDEX`).
- **Index composites (Règle Égalité → Plage)** : Place les colonnes filtrées par `=` avant les colonnes de plage (`>`, `<`, `BETWEEN`) et en ordre de sélectivité décroissante (ex : `INDEX (organization_id, status, created_at DESC)`).
- **Index partiels** : Réduis la taille des index sur les tables chaudes : `CREATE INDEX idx_orders_pending ON orders (created_at) WHERE status = 'pending';`.
- **JSONB & Recherche texte** : Utilise `GIN` (`gin_trgm_ops` ou `jsonb_path_ops`) plutôt qu'un scan séquentiel `LIKE '%...'`.

---

## 3. Migrations Zéro-Downtime (Expand-Contract)

Pour ne jamais bloquer une table en production :
1. **Ajout d'index en SQL brut** : Toujours `CREATE INDEX CONCURRENTLY` (et `atomic = False` dans la migration Django avec `AddIndexConcurrently`).
2. **Ajout de colonne obligatoire** :
   - Étape 1 : Ajouter la colonne en `NULL` (ou avec un `DEFAULT` constant côté PostgreSQL 11+).
   - Étape 2 : Backfiller les données par lots (*batching* de 1 000–5 000 lignes).
   - Étape 3 : Poser `NOT NULL` une fois la table à jour.
3. **Suppression / Renommage de colonne** : Pattern **Expand → Migrate → Contract** sur deux déploiements distincts afin que l'ancien code encore actif ne plante pas.

---

## 4. Sécurité Base de Données & Anti-N+1

- **Principe du moindre privilège** : L'utilisateur applicatif ne doit pas être superuser (`OWNER` séparé des rôles runtime).
- **Multi-tenant / Row Level Security (RLS)** : Active `ENABLE ROW LEVEL SECURITY` sur les tables multi-clients sensibles (ou impose le filtre `organization_id` dès la couche selector).
- **Zéro N+1 & Pagination par Curseur** :
  - Préfère la **Keyset / Cursor Pagination** (`WHERE (created_at, id) < (...)`) à `OFFSET` dès qu'une table dépasse 10 000 lignes.
  - Valide tout plan d'exécution suspect via `EXPLAIN (ANALYZE, BUFFERS)`.

---

## 5. Outils & Références Locaux

- **Patterns PostgreSQL, Django ORM & Prisma** : Consulte [references/postgres_django_patterns.md](references/postgres_django_patterns.md).
- **Audit statique de schémas & migrations** :
  ```bash
  python "<chemin_skill>/database-architect/scripts/db_schema_audit.py" <chemin_projet>
  ```

---

## Checklist Pré-Livraison
- [ ] Aucun `FloatField`/`FLOAT` pour des montants financiers
- [ ] Contraintes `UNIQUE` / `CHECK` / `FK` posées en base et indexées
- [ ] Migrations sans verrou bloquant (`CONCURRENTLY` / ajout nullable d'abord)
- [ ] Pagination par curseur sur les gros flux et `db_schema_audit.py` sans alerte critique
