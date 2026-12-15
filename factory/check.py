import json
import os
import re
import runpy
import time
import urllib.request
from pathlib import Path

REPORT = Path("reports/current")


def directory(app):
    if not re.fullmatch("[a-z][a-z0-9-]{0,30}", app):
        raise ValueError("Identificador inválido")
    return Path("apps") / app


def record(file, obj):
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / file).write_text(
        json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def verify(url, release=None):
    error = None
    for _ in range(20):
        try:
            with urllib.request.urlopen(url + "/health", timeout=4) as response:
                body = json.load(response)
            if body["status"] == "ok" and (not release or body["release"] == release):
                return body["release"]
        except (OSError, ValueError, KeyError) as exc:
            error = exc
        time.sleep(1)
    raise RuntimeError("No se pudo verificar versión y salud") from error


def browser(app, url, public=False):
    from playwright.sync_api import sync_playwright

    errors = []
    with sync_playwright() as pw:
        engine = pw.chromium.launch()
        try:
            page = engine.new_page(viewport={"width": 1360, "height": 880})
            page.on("pageerror", lambda error: errors.append(str(error)))
            with page.expect_response(
                lambda r: r.url.startswith(url + "/api/")
            ) as call:
                page.goto(url, wait_until="networkidle", timeout=30000)
            if not call.value.ok:
                raise RuntimeError("API inaccesible")
            if public:
                # El trabajo con OIDC nunca importa código Python del repositorio hijo.
                if not page.locator("#root").inner_text(timeout=10000).strip():
                    raise RuntimeError("Interfaz pública vacía")
            else:
                runpy.run_path(str(directory(app) / "browser.py"))["check"](page, False)
            from factory.mobile import enabled

            if (public or os.getenv("APK_SHA")) and enabled(app):
                link = page.get_by_role("link", name="Descargar APK")
                if (
                    link.get_attribute("href", timeout=8000)
                    != url + f"/android/{app}.apk"
                ):
                    raise RuntimeError("La web no enlaza la APK verificada")
                page.locator("aside svg").first.wait_for(state="visible")
            if errors:
                raise RuntimeError(str(errors))
            page.screenshot(
                path=str(REPORT / ("cloud.png" if public else "screen.png")),
                full_page=True,
            )
        finally:
            engine.close()
