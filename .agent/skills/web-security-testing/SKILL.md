---
name: web-security-testing
description: "Expert en cybersécurité offensive (Pentester). CRITICAL: ALWAYS use this skill when reviewing code for security vulnerabilities, auditing APIs, or simulating attacks (XSS, SQLi, Auth bypass) to ensure robust application security."
---

# Web Security Testing - Pentester & Red Team (Pro Max)

## Objectif
Conduire des revues de sécurité offensives méthodiques sur le code et les APIs locales : identifier les chaînes exploitables (**Source-to-Sink**), démontrer l'impact via une **Preuve de Concept (PoC)** éthique et fournir le correctif exact.

---

## 1. Matrice OWASP Top 10 & API Security

| Vecteur | CWE | Ce qu'il faut traquer en priorité |
|---|---|---|
| **IDOR / BOLA (A01)** | CWE-639 | Endpoints `/api/orders/{id}` sans vérification `obj.owner == request.user` |
| **Injections SQL / Command (A03)** | CWE-89 / 78 | Requêtes SQL par f-string/concaténation, `.extra()`, `RawSQL`, `subprocess(..., shell=True)` |
| **XSS Stocké / Réfléchi (A03)** | CWE-79 | `dangerouslySetInnerHTML`, `v-html`, `|safe` (Django), `mark_safe()`, URL `javascript:` |
| **Auth & JWT Défaillants (A07)** | CWE-287 / 347 | JWT en `localStorage`, absence d'algorithme forcé (`algorithms=["HS256"]`), `alg: none` |
| **SSRF (A10)** | CWE-918 | `fetch(userUrl)` / `requests.get(url)` côté serveur sans allowlist de domaines/IP privées |
| **Mass Assignment (API3)** | CWE-915 | `Model.objects.create(**request.data)` ou `prisma.user.update({ data: body })` non filtré |
| **CSRF & Race Conditions (TOCTOU)** | CWE-352 / 362 | Mutations `GET`, cookies sans `SameSite`, double dépense solde/coupon sans verrou DB |

---

## 2. Méthodologie Source-to-Sink par Stack

1. **Tracer chaque entrée utilisateur (Source)** : `req.body`, `req.query`, `req.params`, `request.FILES`, en-têtes HTTP (`Host`, `X-Forwarded-For`), webhooks non signés.
2. **Vérifier l'assainissement et les contrôles** : Schéma Zod/Serializer strict ? Vérification d'appartenance objet ? Signature HMAC vérifiée en temps constant (`hmac.compare_digest`) ?
3. **Inspecter les points sensibles (Sink)** :
   - **Django** : `cursor.execute`, `.raw()`, `mark_safe()`, `|safe`, `ALLOWED_HOSTS`, `@csrf_exempt`.
   - **Next.js / React** : Server Actions sans check `session` interne, `dangerouslySetInnerHTML`, variables `NEXT_PUBLIC_*` exposant des secrets.
   - **Node / Express / FastAPI** : `eval()`, `new Function()`, `child_process.exec`, regex vulnérables au ReDoS, requêtes Mongoose `$where` / opérateurs non typés (`{$ne: null}`).

---

## 3. En-têtes HTTP & Cookies Obligatoires

- **En-têtes de sécurité** : `Content-Security-Policy` (sans `unsafe-inline` en prod), `Strict-Transport-Security`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`.
- **Cookies de session / refresh token** : `HttpOnly=True`, `Secure=True`, `SameSite=Lax` (ou `Strict`).

---

## 4. Format Standard du Rapport de Faille

Pour chaque vulnérabilité confirmée, livre systématiquement ces 5 blocs :

1. **Sévérité & Score** : `[Critique / Haute / Moyenne / Basse]` — Score estimé CVSS v3.1 + référence `CWE` / `OWASP`.
2. **Chemin Source → Sink** : `fichier:ligne` (entrée) → `fichier:ligne` (exécution).
3. **Impact Métier** : Exfiltration de données, prise de contrôle de compte, RCE, fraude financière.
4. **Preuve de Concept (PoC)** : Requête HTTP, payload ou test unitaire démontrant l'exploitabilité sur le projet local.
5. **Remédiation Exacte** : Patch de code prêt à appliquer.

---

## 5. Outils, Audit Dépendances & Protocole d'Urgence (ECC v2)

- **Fiches d'attaque & correctifs par stack** : Lis [references/owasp_cheatsheet.md](references/owasp_cheatsheet.md).
- **Scanner SAST Statique (Sinks & Secrets)** :
  ```bash
  python "<chemin_skill>/web-security-testing/scripts/security_scanner.py" <chemin_projet>
  ```
- **Audit des dépendances & Configs IA** : Complète par `npm audit --audit-level=high` / `pip-audit`, et utilise `agent-shield` pour auditer les skills, hooks et configs MCP.
- **Protocole d'Urgence (Secrets Exposés)** : Si un secret actif (clé API, JWT secret, mot de passe DB) est trouvé en dur dans le code ou l'historique git : **STOP immédiat**, signale en priorité **CRITICAL**, exige la **révocation/rotation immédiate** avant toute autre action et fournis la remédiation par variable d'environnement.
- **Délégation** : Sur des PR ou chantiers sensibles (auth, paiement, SQL), délègue la revue dédiée au sous-agent `security-reviewer`.

---

## Porte de Confirmation & Périmètre Autorisé (Avant tout test actif)
- **Mode par défaut = Lecture seule (SAST)** : Analyse d'abord le code source et le routage réel sans solliciter de cible réseau.
- **Validation obligatoire avant tout probe dynamique** :
  1. Exiger l'**URL / IP exacte**, l'**autorisation écrite explicite** et la liste des **exclusions**.
  2. Utiliser exclusivement des **comptes de test synthétiques** (jamais de comptes réels).
  3. **Afficher la commande exacte** à l'utilisateur pour accord avant toute exécution active.
  4. **Stopper immédiatement** en cas d'instabilité du service ou de découverte de données sensibles réelles non attendues.

---

## Contraintes Éthiques
- Périmètre strictement limité au code source et environnements locaux/autorisés de l'utilisateur.
- Ne signale aucune faille sur un code mort inatteignable sans vérifier le routage réel.
