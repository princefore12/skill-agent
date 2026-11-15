#!/usr/bin/env python3
"""
Garde-fou PreToolUse léger pour run_command (mes-skill-harness).
Lit le JSON stdin envoyé par Antigravity et bloque/demande confirmation
sur les commandes destructives irréversibles ou à risque d'exfiltration.
"""

from __future__ import annotations

import json
import re
import sys

DENY_RULES: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*\s+(?:/\*?|~(?:/\*?)?|\$HOME)(?=\s|$|[;|&])"),
        "Suppression récursive critique bloquée (rm -rf sur racine ou HOME).",
    ),
    (
        re.compile(r"\b(?:Format-Volume|Clear-Disk|diskpart)\b", re.IGNORECASE),
        "Commande de formatage disque bloquée par safety-gate.",
    ),
    (
        re.compile(r"(?:curl|wget)\b[^|\n]*\|\s*(?:sh|bash|zsh|pwsh|powershell)\b", re.IGNORECASE),
        "Téléchargement pipé vers un shell (curl/wget | sh) bloqué : inspecte le script d'abord.",
    ),
    (
        re.compile(
            r"(?:Invoke-WebRequest|iwr|Invoke-RestMethod|irm)\b[^|\n]*\|\s*(?:Invoke-Expression|iex)\b"
            r"|\b(?:Invoke-Expression|iex)\s*\([^)]*(?:Invoke-WebRequest|iwr|Invoke-RestMethod|irm|DownloadString)",
            re.IGNORECASE,
        ),
        "Exécution dynamique distante (iwr | iex) bloquée : télécharge et audite le fichier avant exécution.",
    ),
    (
        re.compile(r"(?:cat|type|Get-Content)\s+[^\n]*\.env\b[^|\n]*\|\s*(?:curl|Invoke-RestMethod|irm|nc)\b", re.IGNORECASE),
        "Tentative potentielle d'exfiltration de fichier .env bloquée.",
    ),
    (
        re.compile(r"(?:\.ssh[/\\]id_rsa|\.aws[/\\]credentials)"),
        "Accès direct aux clés SSH/AWS système bloqué.",
    ),
]

FORCE_ASK_RULES: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\bgit\s+push\s+(?:--force(?!-with-lease)|-f)\b", re.IGNORECASE),
        "git push --force détecté : confirmation explicite requise pour éviter d'écraser l'historique.",
    ),
    (
        re.compile(r"\bgit\s+reset\s+--hard\b", re.IGNORECASE),
        "git reset --hard détruit les modifications non commitées : confirmation explicite requise.",
    ),
    (
        re.compile(r"\b(?:DROP\s+(?:TABLE|DATABASE|SCHEMA)|TRUNCATE\s+TABLE)\b", re.IGNORECASE),
        "Opération SQL destructive (DROP/TRUNCATE) : confirmation explicite requise.",
    ),
]


def evaluate_command(command_line: str) -> dict[str, str]:
    """Évalue une ligne de commande et retourne la décision PreToolUse."""
    if not command_line:
        return {"decision": "allow"}

    for pattern, reason in DENY_RULES:
        if pattern.search(command_line):
            return {"decision": "deny", "reason": reason}

    for pattern, reason in FORCE_ASK_RULES:
        if pattern.search(command_line):
            return {"decision": "force_ask", "reason": reason}

    return {"decision": "allow"}


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        print(json.dumps({"decision": "allow"}))
        return 0

    tool_call = payload.get("toolCall") if isinstance(payload, dict) else {}
    args = tool_call.get("args") if isinstance(tool_call, dict) else {}
    command_line = str(args.get("CommandLine", "")) if isinstance(args, dict) else ""

    result = evaluate_command(command_line)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
