# OWASP Cheatsheet — Payloads de Vérification & Correctifs par Stack

## 1. Broken Object Level Authorization (IDOR / CWE-639)
- **Test PoC** : Se connecter avec l'utilisateur A (`id=101`) et appeler `GET /api/invoices/102/` appartenant à l'utilisateur B.
- **Correctif Django** : Filtrer systématiquement par `request.user` dans `get_queryset()` et vérifier `obj.owner_id == request.user.id` dans `has_object_permission`.
- **Correctif Next.js Server Action** :
  ```typescript
  const session = await requireSession();
  const deleted = await db.invoice.deleteMany({ where: { id: invoiceId, userId: session.user.id } });
  if (deleted.count === 0) throw new Error('Forbidden');
  ```

---

## 2. Injection SQL (CWE-89)
- **Test PoC** : Paramètre de recherche `?q=' OR '1'='1` ou tri dynamique `?sort=id;SELECT pg_sleep(5)--`.
- **Correctif** : Paramètres liés obligatoires + allowlist stricte pour les clauses `ORDER BY` / noms de colonnes :
  ```python
  ALLOWED_SORTS = {"created_at", "-created_at", "amount"}
  sort_by = request.query_params.get("sort", "-created_at")
  if sort_by not in ALLOWED_SORTS:
      sort_by = "-created_at"
  ```

---

## 3. XSS via `dangerouslySetInnerHTML` ou URL `javascript:` (CWE-79)
- **Test PoC** : `<img src=x onerror=alert(document.domain)>` ou lien profil `javascript:alert(1)`.
- **Correctif** :
  - Valider les URLs avec Zod (autoriser uniquement `http://` et `https://`).
  - Assainir tout HTML riche avec `DOMPurify.sanitize(html)` avant rendu.

---

## 4. Server-Side Request Forgery (SSRF / CWE-918)
- **Test PoC** : URL d'import ou webhook pointant vers `http://169.254.169.254/latest/meta-data/` ou `http://127.0.0.1:6379`.
- **Correctif** : Résoudre l'IP via `socket.getaddrinfo`, rejeter `ip.is_private`, `ip.is_loopback`, `ip.is_link_local` avec le module Python `ipaddress`, et imposer une allowlist de domaines si possible.

---

## 5. Mass Assignment (CWE-915)
- **Test PoC** : Envoyer `{"email": "a@b.com", "role": "admin", "is_verified": true}` lors de l'inscription ou mise à jour du profil.
- **Correctif** : Toujours utiliser un schéma Zod `.strict()` ou une liste explicite de champs dans `ModelSerializer.Meta.fields` (jamais `fields = "__all__"`).
