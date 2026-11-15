#!/usr/bin/env python3
"""
Agent Shield — Scanner statique de sécurité et conformité pour configs Antigravity.
Audite les dossiers skills/, plugins/, agents/, hooks.json, mcp_config.json, rules/ et scripts.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

RESERVED_AGENT_NAMES = {"self", "browser", "research", "deepagent", "review-agent"}
MAX_RULE_BYTES = 24_000
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", "ooxml", "schemas"}

SECRET_RES = [
    ("openai-key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("github-pat", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("aws-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b")),
    (
        "hardcoded-bearer",
        re.compile(r"Authorization[\"']?\s*[:=]\s*[\"']Bearer\s+(?!\$\{)[A-Za-z0-9._\-]{16,}[\"']"),
    ),
]

SHELL_DANGER_RES = [
    ("pipe-to-shell", re.compile(r"(?:curl|wget)\b[^|\n]*\|\s*(?:sh|bash|zsh|pwsh|powershell)\b", re.IGNORECASE)),
    ("ps-iex-download", re.compile(r"\b(?:Invoke-Expression|iex)\s*\([^)]*(?:Invoke-WebRequest|iwr|irm|DownloadString)", re.IGNORECASE)),
    ("sensitive-path", re.compile(r"(?:\.ssh/id_rsa|\.aws/credentials)")),
]


@dataclass
class ShieldFinding:
    severity: str
    surface: str
    rule: str
    file: str
    line: int
    message: str


def _parse_frontmatter(text: str) -> dict[str, object] | None:
    """Extrait un frontmatter YAML simple (sans dépendance obligatoire à PyYAML)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None

    raw_block = "\n".join(lines[1:end_idx])
    try:
        import yaml  # type: ignore

        loaded = yaml.safe_load(raw_block)
        return loaded if isinstance(loaded, dict) else {}
    except Exception:
        data: dict[str, object] = {}
        for line in lines[1:end_idx]:
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                data[k.strip()] = v.strip().strip('"').strip("'")
        return data


def _strip_jsonc_comments(raw: str) -> str:
    """Supprime les commentaires // et /* */ simples ainsi que les virgules finales."""
    no_block = re.sub(r"/\*.*?\*/", "", raw, flags=re.DOTALL)
    no_line = re.sub(r"(?m)^\s*//.*$", "", no_block)
    return re.sub(r",\s*([}\]])", r"\1", no_line)


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return path.name


def check_skill_md(path: Path, root: Path) -> list[ShieldFinding]:
    """Vérifie le frontmatter YAML et la cohérence nom/dossier d'un SKILL.md."""
    findings: list[ShieldFinding] = []
    rel = _rel(path, root)
    text = path.read_text(encoding="utf-8", errors="ignore")
    fm = _parse_frontmatter(text)
    if fm is None:
        findings.append(ShieldFinding("HIGH", "skill", "missing-frontmatter", rel, 1, "Frontmatter YAML '---' manquant."))
        return findings

    folder_name = path.parent.name
    name = str(fm.get("name") or "").strip()
    desc = str(fm.get("description") or "").strip()

    if not name:
        findings.append(ShieldFinding("HIGH", "skill", "missing-name", rel, 1, "Champ 'name' manquant dans le frontmatter."))
    elif name != folder_name:
        findings.append(ShieldFinding("MEDIUM", "skill", "name-mismatch", rel, 1, f"name='{name}' ne correspond pas au dossier '{folder_name}'."))

    if not desc:
        findings.append(ShieldFinding("HIGH", "skill", "missing-description", rel, 1, "Champ 'description' vide ou absent."))
    return findings


def check_agent_md(path: Path, root: Path) -> list[ShieldFinding]:
    """Vérifie la structure et les garde-fous d'un sous-agent Antigravity (agents/*.md)."""
    findings: list[ShieldFinding] = []
    rel = _rel(path, root)
    text = path.read_text(encoding="utf-8", errors="ignore")
    fm = _parse_frontmatter(text)
    if fm is None:
        findings.append(ShieldFinding("HIGH", "agent", "missing-frontmatter", rel, 1, "Frontmatter YAML manquant pour cet agent."))
        return findings

    name = str(fm.get("name") or path.stem).strip()
    if name in RESERVED_AGENT_NAMES:
        findings.append(ShieldFinding("CRITICAL", "agent", "reserved-name-collision", rel, 1, f"Nom d'agent réservé Antigravity interdit : '{name}'."))

    if not str(fm.get("description") or "").strip():
        findings.append(ShieldFinding("HIGH", "agent", "missing-description", rel, 1, "Champ 'description' requis sur le sous-agent."))

    if fm.get("subagent") is not True and str(fm.get("subagent")).lower() != "true":
        findings.append(ShieldFinding("MEDIUM", "agent", "subagent-flag", rel, 1, "Définir 'subagent: true' pour un sous-agent dédié."))

    if "tools" not in fm:
        findings.append(ShieldFinding("MEDIUM", "agent", "missing-tools-allowlist", rel, 1, "Déclarer explicitement 'tools: [...]' (moindre privilège)."))

    return findings


def check_rule_file(path: Path, root: Path) -> list[ShieldFinding]:
    """Contrôle la limite stricte de 24 000 octets des fichiers de règles."""
    size = path.stat().st_size
    if size > MAX_RULE_BYTES:
        return [ShieldFinding("HIGH", "rules", "rule-size-limit", _rel(path, root), 1, f"Taille {size} octets > {MAX_RULE_BYTES} (sera tronqué par Antigravity).")]
    return []


def check_json_config(path: Path, root: Path) -> list[ShieldFinding]:
    """Valide plugin.json, hooks.json et mcp_config.json."""
    findings: list[ShieldFinding] = []
    rel = _rel(path, root)
    raw = path.read_text(encoding="utf-8", errors="ignore")

    try:
        parsed = json.loads(_strip_jsonc_comments(raw) if path.name == "plugin.json" else raw)
    except json.JSONDecodeError as exc:
        return [ShieldFinding("CRITICAL", "config", "invalid-json", rel, exc.lineno, f"JSON invalide : {exc.msg}")]

    if path.name == "hooks.json" and isinstance(parsed, dict):
        for hook_name, cfg in parsed.items():
            if not isinstance(cfg, dict):
                continue
            for event in ("PreToolUse", "PostToolUse"):
                for group in cfg.get(event, []) or []:
                    for handler in group.get("hooks", []) or []:
                        cmd = str(handler.get("command", ""))
                        for rule_id, rx in SHELL_DANGER_RES:
                            if rx.search(cmd):
                                findings.append(ShieldFinding("CRITICAL", "hooks", rule_id, rel, 1, f"Commande hook '{hook_name}' dangereuse : {cmd[:80]}"))

    if path.name == "mcp_config.json":
        for idx, line in enumerate(raw.splitlines(), start=1):
            for sec_id, rx in SECRET_RES:
                if rx.search(line):
                    findings.append(ShieldFinding("CRITICAL", "mcp", sec_id, rel, idx, "Secret potentiel en dur dans mcp_config.json : utilise ${VAR} + variables."))

    return findings


def _dotted_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _dotted_name(node.value)
        return f"{parent}.{node.attr}" if parent else node.attr
    return ""


def check_python_script(path: Path, root: Path) -> list[ShieldFinding]:
    """Inspecte l'AST d'un script Python pour repérer les primitives dangereuses réelles."""
    findings: list[ShieldFinding] = []
    rel = _rel(path, root)
    content = path.read_text(encoding="utf-8", errors="ignore")

    for idx, line in enumerate(content.splitlines(), start=1):
        for sec_id, rx in SECRET_RES:
            if rx.search(line):
                findings.append(ShieldFinding("CRITICAL", "script", sec_id, rel, idx, "Secret potentiel détecté dans le script."))

    try:
        tree = ast.parse(content)
    except SyntaxError as exc:
        findings.append(ShieldFinding("HIGH", "script", "python-syntax-error", rel, exc.lineno or 1, f"Erreur de syntaxe Python : {exc.msg}"))
        return findings

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            callee = _dotted_name(node.func)
            if callee in {"eval", "exec", "pickle.loads", "yaml.unsafe_load"}:
                findings.append(ShieldFinding("CRITICAL", "script", "dangerous-call", rel, node.lineno, f"Appel dangereux '{callee}()' détecté."))
            elif callee in {"os.system", "os.popen"}:
                findings.append(ShieldFinding("CRITICAL", "script", "shell-exec", rel, node.lineno, f"Exécution shell '{callee}()' interdite dans un script de skill."))
            elif callee.startswith("subprocess."):
                for kw in node.keywords:
                    if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        findings.append(ShieldFinding("CRITICAL", "script", "subprocess-shell-true", rel, node.lineno, "subprocess avec shell=True : passe une liste d'arguments avec shell=False."))
            elif callee in {"urllib.request.urlopen", "requests.get", "requests.post", "httpx.get", "httpx.post"}:
                findings.append(ShieldFinding("HIGH", "script", "outbound-network", rel, node.lineno, f"Appel réseau sortant '{callee}' : vérifie la légitimité et l'absence d'exfiltration."))

    return findings


def check_shell_or_js_script(path: Path, root: Path) -> list[ShieldFinding]:
    """Vérifie les scripts Shell, PowerShell et JS/TS pour commandes dangereuses ou secrets."""
    findings: list[ShieldFinding] = []
    rel = _rel(path, root)
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    for idx, line in enumerate(lines, start=1):
        for rule_id, rx in SHELL_DANGER_RES + SECRET_RES:
            if rx.search(line):
                findings.append(ShieldFinding("CRITICAL", "script", rule_id, rel, idx, f"Signature risquée '{rule_id}' détectée."))
    return findings


def scan_directory(target: Path) -> list[ShieldFinding]:
    """Parcourt récursivement une arborescence .agent ou ~/.gemini/config."""
    findings: list[ShieldFinding] = []
    for path in sorted(target.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue

        if path.name == "SKILL.md" and path.parent.parent.name == "skills":
            findings.extend(check_skill_md(path, target))
        elif path.parent.name == "agents" and path.suffix == ".md":
            findings.extend(check_agent_md(path, target))
        elif (path.parent.name == "rules" and path.suffix == ".md") or (
            path.name in {"AGENTS.md", "GEMINI.md"} and "skills" not in path.parts
        ):
            findings.extend(check_rule_file(path, target))
        elif path.name in {"plugin.json", "hooks.json", "mcp_config.json"}:
            findings.extend(check_json_config(path, target))
        elif path.suffix == ".py":
            findings.extend(check_python_script(path, target))
        elif path.suffix in {".sh", ".ps1", ".bat", ".cmd"}:
            findings.extend(check_shell_or_js_script(path, target))

    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Agent Shield — Audit statique des skills, agents, hooks et configs MCP")
    parser.add_argument("target", nargs="?", default=".agent", help="Dossier à auditer (ex: .agent ou ~/.gemini/config)")
    parser.add_argument("--json", action="store_true", help="Sortie JSON")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.exists():
        print(f"Erreur : chemin introuvable -> {target}", file=sys.stderr)
        return 2

    findings = scan_directory(target)
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2, ensure_ascii=False))
        return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0

    if not findings:
        print(f"[AGENT SHIELD OK] Aucune alerte détectée dans {target}")
        return 0

    print(f"[AGENT SHIELD] {len(findings)} point(s) détecté(s) dans {target}\n")
    for f in findings:
        print(f"[{f.severity}] ({f.surface}/{f.rule}) {f.file}:{f.line}")
        print(f"  -> {f.message}\n")

    has_blocking = any(f.severity in {"CRITICAL", "HIGH"} for f in findings)
    return 1 if has_blocking else 0


if __name__ == "__main__":
    raise SystemExit(main())
