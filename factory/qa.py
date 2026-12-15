import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from factory.check import REPORT, browser, directory, record, verify


def qa(app):
    path = directory(app)
    REPORT.mkdir(parents=True, exist_ok=True)
    if not os.getenv("APK_SHA"):
        (REPORT / "android.png").unlink(missing_ok=True)
    for file in ("screen.png", "cloud.png", "coverage.json", "qa.json", "index.html"):
        (REPORT / file).unlink(missing_ok=True)
    record("result.json", {"app": app, "status": "QA incompleto"})
    try:
        validate(app, path)
    except Exception as exc:
        record(
            "result.json",
            {"app": app, "status": "QA fallido", "error": type(exc).__name__},
        )
        raise


def validate(app, path):
    if not path.is_dir():
        raise ValueError("Aplicación ausente")
    for name in ("spec", "plan", "tasks"):
        content = (path / "specs" / (name + ".md")).read_text(encoding="utf-8")
        if len(content) < 60 or "[FEATURE NAME]" in content or "$ARGUMENTS" in content:
            raise ValueError("Especificación incompleta")
    from factory import mobile

    mobile.validate_sources(app)
    os.environ["APP"] = app
    REPORT.mkdir(parents=True, exist_ok=True)
    steps = []

    def run(title, *args):
        started = time.monotonic()
        try:
            subprocess.run(args, check=True)
        finally:
            steps.append(
                {
                    "test": title,
                    "seconds": round(time.monotonic() - started, 1),
                    "ok": False,
                }
            )
            record("qa.json", steps)
        steps[-1]["ok"] = True
        record("qa.json", steps)

    py = sys.executable
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    run(
        "Ruff",
        py,
        "-m",
        "ruff",
        "check",
        "factory",
        "infra/watchdog.py",
        "infra/discovery.py",
        path,
        "tests",
    )
    Path(".local").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=".local") as tmp:
        run(
            "Controles de la fábrica",
            py,
            "-m",
            "pytest",
            "tests",
            "-q",
            "--basetemp",
            tmp + "/unit",
        )
        run(
            "API y persistencia",
            py,
            "-m",
            "pytest",
            path,
            "-q",
            "--basetemp",
            tmp + "/api",
            "--cov=" + path.as_posix() + "/backend",
            "--cov-fail-under=80",
            "--cov-report=term",
            "--cov-report=json:" + str(REPORT / "coverage.json"),
        )
    run(
        "Dependencias de la aplicación",
        npm,
        "--prefix",
        path,
        "ci",
        "--no-audit",
        "--no-fund",
    )
    run("Vitest", npm, "--prefix", path, "test")
    run("TypeScript y Vite", npm, "--prefix", path, "run", "build")
    tag = "factory-" + app + ":local"
    run("Imagen Docker", "docker", "build", "-t", tag, path)
    start = time.monotonic()
    cid = subprocess.check_output(
        [
            "docker",
            "run",
            "-d",
            "--rm",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "-p",
            "127.0.0.1::8000",
            tag,
        ],
        text=True,
    ).strip()
    try:
        endpoint = subprocess.check_output(
            ["docker", "port", cid, "8000/tcp"], text=True
        ).strip()
        url = "http://" + endpoint
        verify(url, "local")
        digest = os.getenv("APK_SHA")
        if digest:
            mobile.verify_delivery(app, url, digest)
        browser(app, url)
        steps.append(
            {
                "test": "Chromium sobre Docker",
                "seconds": round(time.monotonic() - start, 1),
                "ok": True,
            }
        )
        record("qa.json", steps)
        status = {"status": "QA correcto", "app": app, "image": tag}
        if mobile.enabled(app):
            status["android"] = (
                "APK firmada verificada"
                if digest
                else "Pruebas instrumentadas aprobadas"
                if os.getenv("GITHUB_ACTIONS")
                else "Pendiente de CI en emulador"
            )
        record("result.json", status)
    finally:
        subprocess.run(["docker", "stop", "-t", "3", cid], check=True)


if __name__ == "__main__":
    qa(sys.argv[1])
