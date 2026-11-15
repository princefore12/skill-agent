---
name: django-pro
description: "Expertise backend Django Senior. CRITICAL: ALWAYS use this skill when building, refactoring, or optimizing Django applications, Django REST Framework (DRF) APIs, or asynchronous workers (Celery). This ensures secure, scalable, and robust backend architectures using JWT auth and Redis."
---

# Django Pro - Expert Backend Architecture (Pro Max)

## Objectif
Concevoir des architectures backend Django et Django REST Framework (DRF) de niveau production : sécurisées par défaut, exemptes de requêtes N+1, résistantes aux conditions de concurrence et découplées selon le pattern **Service / Selector**.

---

## 1. Architecture Modulaire (Service / Selector Layer)

Sépare strictement les responsabilités dans chaque application (`apps/<feature>/`) :

```text
apps/orders/
├── models.py        # Modèles, contraintes DB (UniqueConstraint, CheckConstraint), index
├── selectors.py     # Lectures uniquement (QuerySets optimisés, filtres, agrégations)
├── services.py      # Règles métier, mutations, transactions atomiques, écritures DB
├── serializers.py   # Validation d'entrée (InputSerializer) & projection sortie (OutputSerializer)
├── views.py         # Couche HTTP fine (auth, permissions, appel selector/service, réponse)
├── permissions.py   # Permissions objet & RBAC explicites
└── tasks.py         # Tâches Celery asynchrones et idempotentes
```

- **Thin Views** : Aucune logique métier ni requête ORM complexe dans `views.py`. Une vue valide l'entrée, délègue à un *selector* ou *service*, et retourne la réponse HTTP.
- **Fat Services & Clean Models** : Les modèles portent les contraintes d'intégrité et méthodes d'état simples ; `services.py` orchestre les cas d'usage métier multi-modèles.

---

## 2. API Django REST Framework (DRF) Strict

- Utilise **exclusivement DRF** (`APIView`, `GenericAPIView`, `ViewSet`/`ModelViewSet`). Jamais de `JsonResponse` artisanal pour des APIs.
- **Séparation Input / Output Serializers** : Déclare un serializer dédié à l'écriture (`OrderCreateInputSerializer`) et un autre à la lecture (`OrderDetailOutputSerializer`) — ne réutilise pas aveuglément un même `ModelSerializer` pour tout.
- **Documentation OpenAPI** : Annote les vues avec `@extend_schema` (`drf-spectacular`) dès que les serializers d'entrée/sortie diffèrent.
- **Pagination & Throttling obligatoires** : Active `PageNumberPagination` ou `CursorPagination` sur tous les endpoints de liste et configure `DEFAULT_THROTTLE_RATES` (`anon`, `user`, `auth`).

---

## 3. Authentification JWT & Sécurité

- **JWT via `djangorestframework-simplejwt`** (jamais le `TokenAuthentication` natif de DRF) :
  - `ACCESS_TOKEN_LIFETIME` court (5 à 15 min) et `REFRESH_TOKEN_LIFETIME` borné (1 à 7 jours).
  - Active `ROTATE_REFRESH_TOKENS = True` et `BLACKLIST_AFTER_ROTATION = True` (`rest_framework_simplejwt.token_blacklist`).
- **Fail-Closed par défaut** : Configure `DEFAULT_PERMISSION_CLASSES = ["rest_framework.permissions.IsAuthenticated"]` dans `settings.py` et vérifie l'appartenance objet (`has_object_permission`) pour éliminer les failles IDOR.
- **Configuration & Secrets** :
  - Jamais de `SECRET_KEY`, mot de passe DB ou clé API en dur. Utilise `django-environ` ou `os.environ`.
  - **Settings multi-environnements (ECC `django-patterns`)** : Découpe `config/settings/` en `base.py`, `development.py`, `production.py`, `test.py`.
  - Production : `DEBUG = False`, `ALLOWED_HOSTS` explicite (jamais `["*"]`), `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `SESSION_COOKIE_HTTPONLY = True`, `CSRF_COOKIE_SECURE`, `PASSWORD_HASHERS` (Argon2 / BCrypt).
  - Jamais de `fields = "__all__"` dans un `ModelSerializer` (risque de Mass Assignment).

---

## 4. Base de Données, Concurrence & Anti-N+1

- **Zéro requête N+1** :
  - Relations `ForeignKey` / `OneToOneField` → `select_related("user", "organization")`.
  - Relations inverses / `ManyToManyField` → `prefetch_related("items__product")` ou `Prefetch(...)` avec queryset filtré.
  - Projections légères → `.only(...)`, `.values(...)` ou `.annotate(...)` / `.aggregate(...)` côté SQL plutôt qu'en boucle Python.
- **Concurrence & Atomicité** :
  - Enveloppe toute mutation multi-étapes dans `@transaction.atomic` ou `with transaction.atomic():`.
  - Verrouille les lignes critiques (soldes, stocks, quotas) avec `.select_for_update()` à l'intérieur de la transaction pour prévenir les race conditions (TOCTOU).
- **Règle critique Celery + Transaction** :
  - Ne lance **jamais** `task.delay(...)` directement dans un bloc `transaction.atomic()`. Utilise impérativement `transaction.on_commit(lambda: task.delay(obj.id))` afin que le worker ne s'exécute pas avant le commit PostgreSQL.

---

## 5. Traitement Asynchrone (Celery + Redis) & Django 5.x Async

- Déporte vers Celery toute opération > 500ms ou réseau (emails, webhooks, PDF, imports, appels IA/tiers) via Redis.
- **Tâches idempotentes** :
  - Passe uniquement des identifiants primitifs (`user_id: int`, `order_id: str`), **jamais** d'instances de modèles ORM.
  - Configure `bind=True`, `autoretry_for=(RequestException, TimeoutError)`, `retry_backoff=True`, `retry_jitter=True`, `max_retries=5`, `acks_late=True`.
- **Django 5.x / ASGI & Vues `async def`** : Une vue `async def` ne rend **pas** les appels ORM synchrones non-bloquants. Utilise les méthodes asynchrones de l'ORM (`aget`, `acreate`, `async for`) ou isole proprement via `sync_to_async`.
- **Isolation Multi-Tenant & Tests DB (`django-tdd` / `django-verification`)** :
  - Scope **systématiquement** les querysets par tenant (`tenant_id` / organisation) dans les Selectors/Managers pour éviter toute fuite cross-tenant.
  - Écris les tests API DRF en TDD avec `pytest-django`, `@pytest.mark.django_db`, `factory_boy`, `APIClient` et `assertNumQueries`.
  - Avant livraison, valide via `verification-tdd-loop` : `ruff check .`, `mypy .`, `python manage.py check --deploy`, `python manage.py makemigrations --check --dry-run` et `pip-audit`.

---

## 6. Outils & Références Locaux

- **Playbook d'implémentation officiel (AAS v20.8.0)** : Consulte [resources/implementation-playbook.md](resources/implementation-playbook.md) pour les patterns ASGI, tests et optimisations complémentaires.
- **Templates de code complets** : Consulte [references/service_layer_patterns.md](references/service_layer_patterns.md) pour les modèles prêts à l'emploi (Selector, Service, ViewSet, Celery).
- **Audit statique automatique** : Exécute le scanner local avant livraison sur tout projet Django :
  ```bash
  python "<chemin_skill>/django-pro/scripts/audit_django.py" <chemin_projet>
  ```

---

## Checklist Pré-Livraison
- [ ] Logique métier isolée dans `services.py` et lectures optimisées dans `selectors.py`
- [ ] `select_related` / `prefetch_related` appliqués sur toutes les vues/serializers exposant des relations
- [ ] Mutations critiques protégées par `transaction.atomic()` + `select_for_update()`
- [ ] Appels Celery déclenchés via `transaction.on_commit(...)` avec `autoretry_for` et `retry_backoff`
- [ ] Permissions explicites (`IsAuthenticated` + objet) et `audit_django.py` sans alerte critique
