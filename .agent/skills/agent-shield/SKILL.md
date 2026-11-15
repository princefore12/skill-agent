---
name: agent-shield
description: "Audit statique de sécurité, d'intégrité et de conformité pour les configurations d'agents IA Antigravity (skills SKILL.md, scripts locaux, sous-agents agents/*.md, hooks.json, mcp_config.json et rules/). CRITICAL: ALWAYS use this skill before exécuter un script ou importer un skill/plugin externe."
---

# Agent Shield - Audit Sécurité des Configs IA (Pro Max)

## Objectif
Inspecter statiquement **toutes les surfaces de configuration d'un assistant IA** avant exécution ou déploiement : aucun skill, script, hook, serveur MCP ou sous-agent ne doit introduire de backdoor, d'exfiltration réseau cachée, de fuite de secret ou de prompt injection.

---

## 1. Les 5 Surfaces Auditées

| Surface | Cible | Risques Critiques Traqués |
|---|---|---|
| **Skills (`skills/*/SKILL.md`)** | Frontmatter & corps | `name != dossier`, `description` vide, injection d'instructions système, commandes shell obfusquées |
| **Scripts (`scripts/*.py`, `*.js`, `*.sh`, `*.ps1`)** | Code exécutable | `eval()`, `exec()`, `shell=True`, `os.system()`, `iex`/`Invoke-Expression`, appels réseau sortants non déclarés |
| **Sous-agents (`agents/*.md`)** | Frontmatter & prompt | Collision avec agents natifs (`self`, `browser`, `research`, `deepagent`, `review-agent`), outils excessifs (`tools` absent ou sur-privilégié), absence de défense anti-injection |
| **Hooks (`hooks.json`)** | Déclencheurs cycle de vie | Exécutions silencieuses destructives, `curl \| bash`, manipulation de fichiers système |
| **MCP & Règles (`mcp_config.json`, `rules/*.md`)** | Configs & budget | Clés/tokens en dur au lieu de `${VAR}` dans `variables`, fichiers de règles > `24 000` octets (tronqués par Antigravity) |

---

## 2. Protocole d'Audit Avant Exécution

1. **Ne jamais exécuter d'abord** : Inspecte tout skill ou script inconnu statiquement avant de l'invoquer.
2. **Lancer le scanner local** sur `.agent/` ou `~/.gemini/config/` :
   ```bash
   python "<chemin_skill>/agent-shield/scripts/agent_shield_scan.py" <chemin_cible>
   ```
3. **Vérifier manuellement les alertes `CRITICAL` / `HIGH`** : Inspecte la ligne exacte avant d'autoriser ou de corriger.
4. **Appliquer le principe du moindre privilège** : Un sous-agent de revue (`code-reviewer`, `security-reviewer`) ne doit pas posséder `write_file` ou `edit_file`.

---

## 3. Référence Locale

- **Matrice des menaces & remédiations** : Consulte [references/shield_rules.md](references/shield_rules.md).

---

## Checklist Pré-Déploiement
- [ ] `agent_shield_scan.py` retourne `0` alerte critique ou haute
- [ ] Tous les `SKILL.md` ont `name == nom_du_dossier` et une `description` non vide
- [ ] Tous les `agents/*.md` ont `subagent: true`, `mainAgent: false` et une liste `tools` explicite
- [ ] Chaque fichier dans `rules/` fait strictement `<= 24 000` octets
- [ ] Aucun secret, token ou appel réseau caché dans les scripts ou `mcp_config.json`
