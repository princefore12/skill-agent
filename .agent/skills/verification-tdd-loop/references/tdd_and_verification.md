# TDD & Boucle de Vérification — Matrices par Stack

## 1. Frontières de Mocking (Ce qu'il faut mocker vs garder réel)

| Composant | Stratégie Recommandée | Raison |
|---|---|---|
| **Logique métier pure** | Zéro mock (fonctions pures) | Tests rapides, déterministes et fiables |
| **Base de données (Django/SQL)** | Base de test réelle (`@pytest.mark.django_db`) avec rollback | Détecte les erreurs de contraintes, index, migrations et ORM |
| **APIs tierces (Stripe, SendGrid, LLM)** | Mock / Stub déterministe (ou `page.route` en E2E) | Évite les appels réseau lents, payants et non déterministes |
| **Horloge / Aléatoire** | Injecter `now` / `clock` / `uuid_fn` | Élimine les tests instables liés à l'heure ou aux timeouts |

---

## 2. Commandes de Vérification par Stack

### Node.js / TypeScript / Next.js
```bash
npx tsc --noEmit
npm run lint
npm test -- --run
npm run build
npm audit --audit-level=high
```

### Python / Django / FastAPI
```bash
ruff check .
mypy .
python manage.py check --deploy --fail-level WARNING
python manage.py makemigrations --check --dry-run
pytest --cov=apps --cov-report=term-missing
```

### Flutter / Dart
```bash
flutter analyze --fatal-infos
dart format --output=none --set-exit-if-changed .
flutter test --coverage
```

---

## 3. Règle Anti-Faux-Vert
- Ne désactive jamais un test qui échoue (`@pytest.mark.skip`, `test.skip`) pour "faire passer la CI" — répare la cause racine ou mets en quarantaine documentée (`test.fixme`) uniquement pour le flakiness E2E suivi d'un ticket.
- Relance **toujours** la porte complète après le dernier correctif : un résultat passé avant la dernière édition ne prouve rien.
