"""Distribución del binario de la misma imagen, únicamente en una entrega firmada."""

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter()
APK = Path(__file__).parent.parent / "delivery" / "app.apk"


@router.get("/api/android")
def android():
    return {"download": "/android/__SLUG__.apk" if APK.is_file() else None}


@router.get("/android/__SLUG__.apk")
def download():
    if not APK.is_file():
        raise HTTPException(404, "APK aún no publicada")
    return FileResponse(
        APK, media_type="application/vnd.android.package-archive",
        filename="__SLUG__.apk", headers={"Cache-Control": "no-store"}
    )
