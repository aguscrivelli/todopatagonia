"""Prepara únicamente el árbol que Hostinger puede servir; no accede a la red."""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path

REQUIRED = ("index.html", "en/index.html", "pt/index.html", "robots.txt",
            "sitemap.xml", "js/affiliate-clicks.js", "affiliate-click.php")
SKIP = {"node_modules", "scripts", "instagram", "docs", "AGENTS.md", "CLAUDE.md", "README.md"}
WEB_SUFFIXES = {".html", ".css", ".js", ".php", ".json", ".xml", ".txt", ".md",
                ".webmanifest", ".png", ".jpg", ".jpeg", ".webp", ".avif",
                ".gif", ".ico", ".svg", ".woff", ".woff2", ".pdf"}
MARKER = "deployment-todopatagonia.json"


def prepare(source, dest, revision):
    source, dest = Path(source), Path(dest)
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("SHA de origen inválido")
    if not source.is_dir():
        raise ValueError("No se generó el sitio")
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        raise ValueError("El destino temporal debe estar vacío")
    if dest.resolve().is_relative_to(source.resolve()):
        raise ValueError("El destino temporal no puede estar dentro del origen")
    dest.mkdir(parents=True, exist_ok=True)
    checks = {}
    digest = hashlib.sha256()
    total = 0
    for path in sorted(source.rglob("*"), key=lambda p: p.relative_to(source).as_posix()):
        rel = path.relative_to(source)
        if any(part.startswith(".git") or part in SKIP for part in rel.parts):
            continue
        if path.is_symlink() or any(part.startswith(".") for part in rel.parts):
            raise ValueError(f"Revisar archivo oculto o enlace: {rel}")
        if path.is_dir():
            continue
        name = rel.as_posix()
        if name == MARKER:
            raise ValueError("El marcador se genera, no debe existir en el origen")
        if path.suffix.lower() not in WEB_SUFFIXES and name != "js/vendor/leaflet/LICENSE":
            raise ValueError(f"Formato no permitido en la entrega: {rel}")
        if path.suffix.lower() == ".php" and name != "affiliate-click.php":
            raise ValueError(f"PHP no previsto en la entrega: {rel}")
        data = path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        digest.update(name.encode() + b"\0" + bytes.fromhex(sha))
        if name in REQUIRED:
            checks[name] = sha
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        total += 1
    missing = set(REQUIRED).difference(checks)
    if missing:
        raise ValueError(f"Faltan archivos críticos: {sorted(missing)}")
    result = {"source_commit": revision, "tree_sha256": digest.hexdigest(),
              "files": total, "checks": checks}
    (dest / MARKER).write_text(json.dumps(result, sort_keys=True) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source")
    cli.add_argument("destination")
    cli.add_argument("source_commit")
    args = cli.parse_args()
    print(json.dumps(prepare(args.source, args.destination, args.source_commit), sort_keys=True))
