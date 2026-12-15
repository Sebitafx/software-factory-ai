import hashlib
import io
import zipfile
from pathlib import Path
from unittest.mock import Mock

import pytest

from factory import projects
from factory.new import scaffold
from factory.package import inspect_package
from factory.projects import register

SHA = "a" * 40


def sample(path):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.comment = SHA.encode()
        z.writestr(path, "contenido")
    raw = out.getvalue()
    return raw, hashlib.sha256(raw).hexdigest()


def test_delivery(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    raw, digest = sample("app-turnos/backend/main.py")
    with pytest.raises(ValueError, match="dañado"):
        inspect_package(raw + b"!", "turnos", SHA, digest, True)
    with pytest.raises(ValueError, match="Versión"):
        inspect_package(raw, "turnos", "b" * 40, digest, True)
    inspect_package(raw, "turnos", SHA, digest, True)
    assert Path("apps/turnos/backend/main.py").read_text() == "contenido"
    with pytest.raises(FileExistsError):
        inspect_package(raw, "turnos", SHA, digest, True)


@pytest.mark.parametrize(
    "path",
    [
        "app-otra/file.py",
        "app-turnos/../infra/a",
        "app-turnos/.env",
        "app-turnos/key.pem",
        "app-turnos/key.dpapi",
        "app-turnos/signing.jks",
        "app-turnos/delivery/app.apk",
        "/tmp/a",
    ],
)
def test_bad_source(tmp_path, monkeypatch, path):
    monkeypatch.chdir(tmp_path)
    raw, digest = sample(path)
    with pytest.raises(ValueError):
        inspect_package(raw, "turnos", SHA, digest, True)
    assert not Path("apps").exists()


def test_foreign_repository(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    dest = scaffold("turnos")
    assert (dest / ".github/workflows/qa.yml").exists()
    assert (dest / "ruff.toml").exists()
    assert not (dest / "app.tsx").exists()
    calls = Mock(side_effect=["main", "", ""])
    monkeypatch.setattr(projects, "git", calls)
    monkeypatch.setattr(
        projects,
        "lookup",
        lambda _: {
            "private": True,
            "full_name": "Sebitafx/app-turnos",
            "description": "Otro proyecto",
        },
    )
    with pytest.raises(RuntimeError, match="Nombre ocupado"):
        register("turnos")
    assert calls.call_count == 3
