"""Contrato que comparten el paquete, la imagen de QA y la entrega HTTPS."""

import hashlib
import json
import re
import urllib.request

from factory.check import directory

LEGACY = {"inventario", "reservas"}


def enabled(app):
    directory(app)
    return app not in LEGACY


def secret_name(app):
    directory(app)
    return "ANDROID_" + app.replace("-", "_").upper()


def validate_sources(app):
    root = directory(app)
    if enabled(app):
        for relative in [
            "android/build.gradle.kts",
            "android/src/main/AndroidManifest.xml",
            "backend/mobile.py",
            "AndroidDownload.tsx",
            ".github/workflows/android.yml",
        ]:
            if not (root / relative).is_file():
                raise ValueError("Falta el componente Android " + relative)
        if not list((root / "android/src/androidTest").rglob("*.kt")):
            raise ValueError("Faltan pruebas instrumentadas de Android")


def verify_delivery(app, url, digest=None, discovery=None):
    def get_json(path):
        with urllib.request.urlopen(path, timeout=10) as response:
            return json.load(response)

    if discovery:
        route = get_json(discovery + "/apps/" + app)
        if route.get("app") != app or route.get("url") != url:
            raise ValueError("El directorio no reconoce el servidor")
    health = get_json(url + "/health")
    if health.get("app") != app or health.get("api") != 1:
        raise ValueError("API móvil incompatible")
    expected = f"/android/{app}.apk"
    if get_json(url + "/api/android").get("download") != expected:
        raise ValueError("Enlace de descarga ausente")
    with urllib.request.urlopen(url + expected, timeout=40) as response:
        if (
            response.geturl() != url + expected
            or response.headers.get_content_type()
            != "application/vnd.android.package-archive"
        ):
            raise ValueError("Respuesta APK inesperada")
        actual = hashlib.file_digest(response, "sha256").hexdigest()
    if digest and actual != digest:
        raise ValueError("La APK difiere del artefacto firmado")
    return actual


def directory_url(value):
    if not re.fullmatch(
        r"https://[a-z0-9]+[.]execute-api[.]us-east-1[.]amazonaws[.]com", value
    ):
        raise ValueError("Falta configurar DISCOVERY_URL en la fábrica")
    return value
