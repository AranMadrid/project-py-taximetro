"""Persistencia SQLite para el taxímetro (Fase 4)."""

import sqlite3
from datetime import datetime
from pathlib import Path

from taximetro import CARPETA, HISTORIAL as CSV_HISTORIAL

DB_PATH = CARPETA / "taximetro.db"


def conectar(ruta=DB_PATH):
    ruta = Path(ruta)
    conn = sqlite3.connect(ruta)
    conn.row_factory = sqlite3.Row
    return conn


def inicializar_db(ruta=DB_PATH):
    conn = conectar(ruta)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS carreras (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT NOT NULL,
                hora TEXT NOT NULL,
                duracion_s INTEGER NOT NULL,
                importe REAL NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def guardar_carrera_db(inicio, duracion, importe, ruta=DB_PATH):
    inicializar_db(ruta)
    conn = conectar(ruta)
    try:
        conn.execute(
            "INSERT INTO carreras (fecha, hora, duracion_s, importe) VALUES (?, ?, ?, ?)",
            (
                inicio.strftime("%Y-%m-%d"),
                inicio.strftime("%H:%M:%S"),
                int(round(duracion)),
                round(float(importe), 2),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def listar_carreras(ruta=DB_PATH, fecha=None):
    inicializar_db(ruta)
    conn = conectar(ruta)
    try:
        if fecha:
            cur = conn.execute(
                "SELECT id, fecha, hora, duracion_s, importe FROM carreras WHERE fecha = ? ORDER BY id",
                (fecha,),
            )
        else:
            cur = conn.execute(
                "SELECT id, fecha, hora, duracion_s, importe FROM carreras ORDER BY id"
            )
        return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()


def carreras_de_hoy_db(ruta=DB_PATH, ahora=None):
    ahora = ahora or datetime.now()
    return listar_carreras(ruta=ruta, fecha=ahora.strftime("%Y-%m-%d"))


def migrar_desde_csv(csv_ruta=CSV_HISTORIAL, db_ruta=DB_PATH):
    """Migra historial CSV existente a SQLite (idempotente por contenido exacto)."""
    csv_ruta = Path(csv_ruta)
    inicializar_db(db_ruta)
    if not csv_ruta.exists():
        return 0
    import csv

    conn = conectar(db_ruta)
    insertadas = 0
    try:
        with open(csv_ruta, newline="", encoding="utf-8") as f:
            lector = csv.DictReader(f)
            for fila in lector:
                fecha = (fila.get("fecha") or "").strip()
                hora = (fila.get("hora") or "").strip()
                duracion = (fila.get("duracion_s") or "").strip()
                importe = (fila.get("importe") or "").strip()
                if not all([fecha, hora, duracion, importe]):
                    continue
                try:
                    duracion_i = int(float(duracion))
                    importe_f = round(float(importe), 2)
                except (TypeError, ValueError):
                    continue
                cur = conn.execute(
                    """
                    SELECT 1 FROM carreras
                    WHERE fecha=? AND hora=? AND duracion_s=? AND ABS(importe-?) < 0.001
                    LIMIT 1
                    """,
                    (fecha, hora, duracion_i, importe_f),
                )
                if cur.fetchone():
                    continue
                conn.execute(
                    "INSERT INTO carreras (fecha, hora, duracion_s, importe) VALUES (?, ?, ?, ?)",
                    (fecha, hora, duracion_i, importe_f),
                )
                insertadas += 1
        conn.commit()
        return insertadas
    finally:
        conn.close()
