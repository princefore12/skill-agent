# Mes Skill Harness (ECC v2)

Plugin compagnon pour Antigravity regroupant :
- **5 sous-agents spécialisés** (`agents/*.md`) : `code-reviewer`, `security-reviewer`, `code-architect`, `e2e-runner`, `build-error-resolver`.
- **Règles globales d'ingénierie** (`rules/AGENTS.md`) : Pre-Report Gate (> 80 % de certitude), recherche préalable, boucle de vérification et délégation propre.
- **Garde-fou sécuritaire** (`hooks.json` + `hooks/safety_gate.py`) : filtre `PreToolUse` sur `run_command` bloquant les commandes destructives ou à risque d'exfiltration.
