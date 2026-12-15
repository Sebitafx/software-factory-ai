"""Prueba de la imagen con una base de datos desechable."""

from playwright.sync_api import sync_playwright

from browser import check

with sync_playwright() as pw:
    engine = pw.chromium.launch()
    try:
        page = engine.new_page(viewport={"width": 1360, "height": 880})
        page.goto("http://127.0.0.1:8080", wait_until="networkidle")
        check(page, False)
        page.screenshot(path="screen.png", full_page=True)
    finally:
        engine.close()
