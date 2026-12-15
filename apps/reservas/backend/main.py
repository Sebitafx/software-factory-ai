import os
import sqlite3
from contextlib import closing
from datetime import date, datetime
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

DB = os.getenv("DB_PATH", "reservas.sqlite")
app = FastAPI(title="Turno de estudio")


class Booking(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    room: Literal["Cedro", "Olivo", "Pino"]
    day: date
    hour: int = Field(strict=True, ge=8, le=18)
    alias: str = Field(min_length=1, max_length=36)


def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT, room TEXT NOT NULL, day TEXT NOT NULL,
    hour INTEGER NOT NULL, alias TEXT NOT NULL, UNIQUE(day,room,hour))""")
    return db


@app.get("/health")
def health():
    with closing(connect()) as db:
        db.execute("SELECT count(*) FROM bookings").fetchone()
    return {"status": "ok", "release": os.getenv("RELEASE", "local")}


@app.get("/api/bookings")
def list_day(day: date):
    with closing(connect()) as db:
        return [
            dict(r)
            for r in db.execute(
                "SELECT * FROM bookings WHERE day=? ORDER BY hour,room",
                (day.isoformat(),),
            )
        ]


@app.post("/api/bookings", status_code=201)
def reserve(data: Booking):
    now = datetime.now(ZoneInfo("America/Lima"))
    if (data.day, data.hour) <= (now.date(), now.hour):
        raise HTTPException(422, "Elige una hora futura.")
    try:
        with closing(connect()) as db, db:
            cur = db.execute(
                "INSERT INTO bookings(room,day,hour,alias) VALUES(?,?,?,?)",
                (data.room, data.day.isoformat(), data.hour, data.alias),
            )
            return {"id": cur.lastrowid}
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "Ese turno ya fue reservado.") from exc


@app.delete("/api/bookings/{key}")
def cancel(key: int):
    with closing(connect()) as db, db:
        if not db.execute("DELETE FROM bookings WHERE id=?", (key,)).rowcount:
            raise HTTPException(404, "La reserva ya no existe.")
        return {"cancelled": key}


if Path("public").is_dir():
    app.mount("/", StaticFiles(directory="public", html=True))
