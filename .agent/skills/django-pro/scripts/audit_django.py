#!/usr/bin/env python3
"""
Audit statique pour projets Django / DRF.
Détecte les risques N+1, configurations dangereuses, vues sans permissions
et appels Celery exécutés dans une transaction sans transaction.on_commit().
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "node_modules",
    "migrations",
    "staticfiles",
    "dist",
    "build",
}

VIEW_BASES = {"APIView", "GenericAPIView", "ViewSet", "ModelViewSet", "ReadOnlyModelViewSet"}


@dataclass
class Finding:
    severity: str
    category: str
    file: str
    line: int
    message: str
    snippet: str


def iter_python_files(root: Path) -> list[Path]:
    """Retourne les fichiers Python du projet en ignorant les dossiers techniques."""
    files: list[Path] = []
    for path in root.rglob("*.py"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        files.append(path)
    return sorted(files)


def scan_settings_and_secrets(path: Path, lines: list[str], rel_path: str) -> list[Finding]:
    """Vérifie DEBUG, ALLOWED_HOSTS et SECRET_KEY codés en dur."""
    findings: list[Finding] = []
    is_settings = "settings" in path.parts or path.name.startswith("settings")
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue

        if is_settings and re.match(r"^DEBUG\s*=\s*True\b", stripped):
            findings.append(Finding(
                severity="HIGH",
                category="Config",
                file=rel_path,
                line=idx,
                message="DEBUG = True en dur. Utilise une variable d'environnement (False par défaut).",
                snippet=stripped,
            ))

        if is_settings and re.match(r"^ALLOWED_HOSTS\s*=\s*\[\s*['\"]\*['\"]\s*\]", stripped):
            findings.append(Finding(
                severity="HIGH",
                category="Security",
                file=rel_path,
                line=idx,
                message="ALLOWED_HOSTS = ['*'] autorise le Host Header Poisoning.",
                snippet=stripped,
            ))

        if re.match(r"^SECRET_KEY\s*=\s*['\"][^'\"]{8,}['\"]", stripped):
            if "django-insecure-" in stripped or not any(k in stripped for k in ("env", "environ", "getenv")):
                findings.append(Finding(
                    severity="CRITICAL",
                    category="Secret",
                    file=rel_path,
                    line=idx,
                    message="SECRET_KEY codée en dur. Charge-la via django-environ ou os.environ.",
                    snippet=stripped[:90],
                ))

        if is_settings and re.match(r"^(?:SESSION|CSRF)_COOKIE_HTTPONLY\s*=\s*False\b", stripped):
            findings.append(Finding(
                severity="HIGH",
                category="Security",
                file=rel_path,
                line=idx,
                message="Cookie sensible sans HttpOnly=True : exposé au vol via XSS.",
                snippet=stripped[:90],
            ))

        if re.match(r"^fields\s*=\s*['\"]__all__['\"]", stripped):
            findings.append(Finding(
                severity="HIGH",
                category="Mass Assignment",
                file=rel_path,
                line=idx,
                message="Serializer avec fields='__all__' : déclare explicitement les champs autorisés (CWE-915).",
                snippet=stripped[:90],
            ))
    return findings


def scan_n_plus_one(path: Path, lines: list[str], rel_path: str) -> list[Finding]:
    """Repère les requêtes .objects.all()/.filter() sans select_related/prefetch_related."""
    if path.name not in {"views.py", "viewsets.py", "selectors.py", "serializers.py"} and "views" not in path.parts:
        return []

    findings: list[Finding] = []
    content = "\n".join(lines)
    pattern = re.compile(r"\.objects\.(all|filter|exclude)\(")
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("#") or not pattern.search(line):
            continue
        # Vérifie une fenêtre de 4 lignes pour un chaînage multi-lignes
        window = "\n".join(lines[max(0, idx - 1) : min(len(lines), idx + 4)])
        has_eager = any(tok in window for tok in ("select_related", "prefetch_related", ".count()", ".exists()", ".values", ".aggregate"))
        if not has_eager and "queryset =" in line or (not has_eager and path.name in {"views.py", "selectors.py"}):
            # Évite de sur-signaler les lookups simples .first()/.get()
            if ".first()" in window or ".get(" in window:
                continue
            findings.append(Finding(
                severity="MEDIUM",
                category="N+1 Risk",
                file=rel_path,
                line=idx,
                message="QuerySet sans select_related/prefetch_related visible : vérifie les accès FK/M2M.",
                snippet=stripped[:100],
            ))
    return findings


def _get_base_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ""


def _class_defines_permissions(class_node: ast.ClassDef) -> bool:
    for item in class_node.body:
        if isinstance(item, ast.Assign):
            for target in item.targets:
                if isinstance(target, ast.Name) and target.id == "permission_classes":
                    return True
        if isinstance(item, ast.FunctionDef) and item.name == "get_permissions":
            return True
    return False


def _subtree_has_call(node: ast.AST, attr_names: set[str]) -> list[ast.Call]:
    calls: list[ast.Call] = []
    for child in ast.walk(node):
        if isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute):
            if child.func.attr in attr_names:
                calls.append(child)
    return calls


def _is_atomic_context(node: ast.AST) -> bool:
    if isinstance(node, ast.With):
        for item in node.items:
            ctx = ast.unparse(item.context_expr) if hasattr(ast, "unparse") else ""
            if "atomic" in ctx:
                return True
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        for dec in node.decorator_list:
            dec_str = ast.unparse(dec) if hasattr(ast, "unparse") else ""
            if "atomic" in dec_str:
                return True
    return False


def scan_ast_patterns(content: str, lines: list[str], rel_path: str) -> list[Finding]:
    """Analyse AST : vues DRF sans permission_classes et Celery sans on_commit."""
    findings: list[Finding] = []
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return findings

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            bases = {_get_base_name(b) for b in node.bases}
            if bases & VIEW_BASES and not _class_defines_permissions(node):
                findings.append(Finding(
                    severity="MEDIUM",
                    category="Permissions",
                    file=rel_path,
                    line=node.lineno,
                    message=f"La vue `{node.name}` ne définit pas explicitement `permission_classes`.",
                    snippet=lines[node.lineno - 1].strip()[:100],
                ))

        if _is_atomic_context(node):
            celery_calls = _subtree_has_call(node, {"delay", "apply_async"})
            on_commit_calls = _subtree_has_call(node, {"on_commit"})
            if celery_calls and not on_commit_calls:
                for call in celery_calls:
                    findings.append(Finding(
                        severity="HIGH",
                        category="Concurrency",
                        file=rel_path,
                        line=call.lineno,
                        message="Appel Celery (.delay/.apply_async) dans transaction.atomic() sans transaction.on_commit().",
                        snippet=lines[call.lineno - 1].strip()[:100],
                    ))
    return findings


def audit_project(root: Path) -> list[Finding]:
    """Exécute tous les contrôles statiques sur le répertoire cible."""
    all_findings: list[Finding] = []
    for path in iter_python_files(root):
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        lines = content.splitlines()
        rel_path = str(path.relative_to(root)) if path != root else path.name
        all_findings.extend(scan_settings_and_secrets(path, lines, rel_path))
        all_findings.extend(scan_n_plus_one(path, lines, rel_path))
        all_findings.extend(scan_ast_patterns(content, lines, rel_path))
    return all_findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit statique Django / DRF Pro Max")
    parser.add_argument("target", nargs="?", default=".", help="Chemin du projet Django à auditer")
    parser.add_argument("--json", action="store_true", help="Affiche la sortie au format JSON")
    args = parser.parse_args()

    root = Path(args.target).resolve()
    if not root.exists():
        print(f"Erreur : chemin introuvable -> {root}", file=sys.stderr)
        return 2

    findings = audit_project(root)
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2, ensure_ascii=False))
        return 0

    if not findings:
        print(f"[OK] Aucune anomalie Django critique détectée dans {root}")
        return 0

    print(f"[AUDIT DJANGO] {len(findings)} point(s) détecté(s) dans {root}\n")
    for f in findings:
        print(f"[{f.severity}] {f.category} | {f.file}:{f.line}")
        print(f"  -> {f.message}")
        print(f"  -> {f.snippet}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
