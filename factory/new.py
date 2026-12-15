"""Inicializa un repositorio autocontenido sin copiar otro proyecto."""

import argparse
import subprocess
from pathlib import Path

from factory.check import directory

ROOT = Path(__file__).resolve().parents[1]
BLUEPRINT = ROOT / "blueprint"
SUPPORT = (
    ".github/workflows/android.yml",
    "AndroidDownload.tsx",
    "backend/mobile.py",
    "delivery/README.txt",
    *(
        p.relative_to(BLUEPRINT).as_posix()
        for p in sorted((BLUEPRINT / "android").rglob("*"))
        if p.is_file()
        and p.suffix in {".kts", ".kt", ".xml", ".sh", ".properties"}
        and not set(p.parts).intersection({"build", ".gradle", ".idea"})
        and p.name != "local.properties"
    ),
    ".dockerignore",
    ".gitignore",
    ".gitattributes",
    ".github/workflows/qa.yml",
    "Dockerfile",
    "package.json",
    "package-lock.json",
    "requirements.txt",
    "runtime.txt",
    "ruff.toml",
    "smoke.py",
    "tsconfig.json",
    "vite.config.js",
    "README.md",
)


def install(app):
    dest = directory(app)
    for relative in SUPPORT:
        target = dest / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        text = (BLUEPRINT / relative).read_text(encoding="utf-8")
        if relative.startswith("package"):
            text = text.replace('"name": "software-factory-ai"', f'"name": "app-{app}"')
        with target.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(
                text.replace("__PACKAGE__", app.replace("-", "_"))
                .replace("__SLUG__", app)
                .replace("__TITLE__", app.replace("-", " ").title())
            )


def scaffold(name):
    dest = directory(name)
    if dest.exists():
        raise FileExistsError(
            "La aplicación ya existe. Edita el repositorio existente."
        )
    dest.mkdir(parents=True)
    (dest / "backend").mkdir()
    (dest / "backend/__init__.py").touch()
    install(name)
    specs = dest / "specs"
    specs.mkdir()
    for kind in ("spec", "plan", "tasks"):
        template = ROOT / ".specify/templates" / (kind + "-template.md")
        (specs / (kind + ".md")).write_text(
            template.read_text(encoding="utf-8"), encoding="utf-8"
        )
    subprocess.run(["git", "init", "-b", "main", str(dest)], check=True)
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("app")
    print(scaffold(parser.parse_args().app))
