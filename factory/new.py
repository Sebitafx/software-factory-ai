"""Materializa una plantilla editable y los artefactos base de Spec Kit."""

import argparse
from pathlib import Path
from shutil import copyfile

from factory.check import directory


def scaffold(name):
    dest = directory(name)
    if dest.exists():
        raise FileExistsError(
            "La aplicación ya existe. Edita su código conservando sus datos."
        )
    dest.mkdir()
    (dest / "backend").mkdir()
    for relative in (
        "backend/main.py",
        "app.tsx",
        "browser.py",
        "index.html",
        "stats.test.ts",
        "stats.ts",
        "style.css",
        "test_api.py",
    ):
        source = Path("apps/inventario") / relative
        if not source.resolve().is_relative_to(Path("apps/inventario").resolve()):
            raise ValueError("Ruta fuera de la plantilla")
        copyfile(source, dest / relative)
    specs = dest / "specs"
    specs.mkdir()
    for kind in ("spec", "plan", "tasks"):
        template = Path(".specify/templates") / (kind + "-template.md")
        (specs / (kind + ".md")).write_text(
            template.read_text(encoding="utf-8"), encoding="utf-8"
        )
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("app")
    print(scaffold(parser.parse_args().app))
