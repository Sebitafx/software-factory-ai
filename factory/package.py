"""Empaqueta únicamente el commit Git de la app y valida su integridad al recibirlo."""

import hashlib
import io
import re
import stat
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

from factory.check import directory


def bundle(app, revision):
    repo = directory(app)
    if not (repo / ".git").is_dir() or not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("Repositorio o versión inválidos")
    raw = subprocess.check_output(
        [
            "git",
            "-C",
            str(repo),
            "archive",
            "--format=zip",
            f"--prefix=app-{app}/",
            revision,
        ]
    )
    digest = hashlib.sha256(raw).hexdigest()
    inspect_package(raw, app, revision, digest)
    return raw, digest


def inspect_package(raw, app, revision, digest, extract=False):
    dest = directory(app)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Paquete dañado")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if archive.comment != revision.encode("ascii"):
            raise ValueError("Versión inesperada")
        files = []
        for entry in archive.infolist():
            parts = PurePosixPath(entry.filename).parts
            if (
                not parts
                or parts[0] != "app-" + app
                or ".." in parts
                or "\\" in entry.filename
                or ":" in entry.filename
                or stat.S_ISLNK(entry.external_attr >> 16)
            ):
                raise ValueError("Ruta o enlace no admitido")
            if entry.is_dir():
                continue
            if len(parts) < 2 or any(
                p.lower().startswith(".env")
                or p.lower() in (".git", ".aws", ".local", "node_modules")
                or p.lower().endswith(
                    (
                        ".pem",
                        ".key",
                        ".dpapi",
                        ".jks",
                        ".keystore",
                        ".p12",
                        ".apk",
                        ".aab",
                        ".tfstate",
                        ".sqlite",
                        ".sqlite3",
                    )
                )
                for p in parts
            ):
                raise ValueError("El paquete incluye un archivo local o reservado")
            files.append((entry, Path(*parts[1:])))
        if extract:
            dest.mkdir(parents=True, exist_ok=False)
            for entry, relative in files:
                target = dest / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as out:
                    out.write(archive.read(entry))


if __name__ == "__main__":
    app, revision, digest, filename = sys.argv[1:]
    inspect_package(Path(filename).read_bytes(), app, revision, digest, True)
