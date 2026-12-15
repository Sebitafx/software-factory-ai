import os
import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="Almacén")
DB = os.getenv("DB_PATH", "app.sqlite")


class Product(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, strict=True)
    name: str = Field(min_length=1, max_length=70)
    group: str = Field(min_length=1, max_length=40)
    stock: int = Field(ge=0, le=999999)
    minimum: int = Field(ge=0, le=999999)


class Movement(BaseModel):
    delta: int = Field(strict=True, ge=-999999, le=999999)


def connect():
    db = sqlite3.connect(DB, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS products(
        id INTEGER PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE,
        category TEXT NOT NULL, stock INTEGER NOT NULL CHECK(stock>=0),
        minimum INTEGER NOT NULL)""")
    return db


@app.get("/health")
def health():
    with closing(connect()) as db:
        db.execute("SELECT count(*) FROM products").fetchone()
    return {"status": "ok", "release": os.getenv("RELEASE", "local")}


@app.get("/api/products")
def products():
    with closing(connect()) as db:
        return [
            dict(row) for row in db.execute("SELECT * FROM products ORDER BY id DESC")
        ]


@app.post("/api/products", status_code=201)
def create(item: Product):
    try:
        with closing(connect()) as db, db:
            cur = db.execute(
                "INSERT INTO products(name,category,stock,minimum) VALUES(?,?,?,?)",
                (item.name, item.group, item.stock, item.minimum),
            )
            return {"id": cur.lastrowid}
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "Ese producto ya existe.") from exc


@app.post("/api/products/{key}/movements")
def move(key: int, change: Movement):
    if not change.delta:
        raise HTTPException(422, "La cantidad debe ser distinta de cero.")
    with closing(connect()) as db, db:
        row = db.execute(
            "UPDATE products SET stock=stock+? WHERE id=? AND stock+? BETWEEN 0 AND 999999 RETURNING stock",
            (change.delta, key, change.delta),
        ).fetchone()
        if not row:
            if not db.execute("SELECT 1 FROM products WHERE id=?", (key,)).fetchone():
                raise HTTPException(404, "Producto desconocido.")
            raise HTTPException(
                409, "La operación excede el stock disponible o permitido."
            )
        return {"stock": row[0]}


if Path("public").is_dir():
    app.mount("/", StaticFiles(directory="public", html=True))
