import base64
import html
import json
import os
import sys
from datetime import UTC, datetime

from factory.check import REPORT, directory


def report(app):
    REPORT.mkdir(parents=True, exist_ok=True)
    esc = html.escape

    def read(name, default):
        f = REPORT / name
        return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else default

    result = read("result.json", {"status": "Sin resultado verificable"})
    if result.get("app", app) != app:
        raise ValueError("Las evidencias corresponden a otra aplicación")
    status = os.getenv("JOB_STATUS", "local")
    if status in ("failure", "cancelled"):
        result = {"status": status, "stage": "Consultar el registro de Actions"}
        (REPORT / "result.json").write_text(json.dumps(result), encoding="utf-8")
    coverage = (
        read("coverage.json", {}).get("totals", {}).get("percent_covered_display")
    )
    run = os.getenv("GITHUB_RUN_ID", "local")
    sha = os.getenv("APP_SHA") or os.getenv("GITHUB_SHA", "local")
    out = [
        """<!doctype html><html lang=es><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>Informe de ejecución</title>
<style>body{margin:auto;padding:4vw;max-width:1000px;background:#f1f5f6;font:16px/1.6 system-ui;color:#19363b}header{background:#103a40;color:white;padding:32px;border-radius:20px}h1{font-size:36px;margin:8px 0}small{letter-spacing:1px}pre,section,details{background:white;white-space:pre-wrap;overflow-wrap:anywhere;padding:20px;margin:12px 0;border-radius:12px}summary{cursor:pointer}img{width:100%;border-radius:16px}span{float:right}b{color:#08765f}</style>""",
        f"<header><small>SOFTWARE FACTORY · {esc(run)}</small><h1>{esc(app.title())}</h1>{datetime.now(UTC):%d/%m/%Y %H:%M UTC} · {esc(sha[:12])}</header>",
    ]
    for item in read("qa.json", []):
        out.append(
            f"<section><span>{item['seconds']} s</span><b>{'✓' if item['ok'] else '✗'}</b> &nbsp; {esc(item['test'])}</section>"
        )
    if coverage:
        out.append(f"<section>Cobertura del backend <b>{esc(coverage)} %</b></section>")
    out.append(
        "<h2>Resultado</h2><pre>"
        + esc(json.dumps(result, ensure_ascii=False, indent=2))
        + "</pre>"
    )
    for name in ["spec", "plan", "tasks"]:
        src = directory(app) / "specs" / (name + ".md")
        if not src.exists():
            src = REPORT / "specs" / (name + ".md")
        if src.exists():
            out.append(
                f"<details><summary>{name}.md</summary>{esc(src.read_text(encoding='utf-8'))}</details>"
            )
    for file, title in [
        ("screen.png", "Prueba aislada"),
        ("android.png", "Inicio de la APK firmada"),
        ("cloud.png", "Comprobación HTTPS"),
    ]:
        if (REPORT / file).exists():
            out.append(
                f'<h2>{title}</h2><img alt="{title}" src="data:image/png;base64,'
                + base64.b64encode((REPORT / file).read_bytes()).decode()
                + '">'
            )
    (REPORT / "index.html").write_text("".join(out) + "</html>", encoding="utf-8")


if __name__ == "__main__":
    report(sys.argv[1])
