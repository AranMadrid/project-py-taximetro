"""Tests de base de datos SQLite (Fase 4)."""

from datetime import datetime

import db


def test_inicializar_y_guardar_carrera(tmp_path):
    ruta = tmp_path / "taximetro.db"
    db.inicializar_db(ruta)
    db.guardar_carrera_db(datetime(2026, 5, 18, 12, 0, 0), 12, 0.7, ruta=ruta)
    filas = db.listar_carreras(ruta)
    assert len(filas) == 1
    assert filas[0]["fecha"] == "2026-05-18"
    assert filas[0]["importe"] == 0.7


def test_carreras_de_hoy_db(tmp_path):
    ruta = tmp_path / "taximetro.db"
    db.guardar_carrera_db(datetime(2026, 5, 17, 23, 0, 0), 10, 0.2, ruta=ruta)
    db.guardar_carrera_db(datetime(2026, 5, 18, 8, 0, 0), 20, 0.5, ruta=ruta)
    filas = db.carreras_de_hoy_db(ruta, ahora=datetime(2026, 5, 18, 9, 0, 0))
    assert len(filas) == 1
    assert filas[0]["duracion_s"] == 20


def test_migrar_desde_csv(tmp_path):
    csv_ruta = tmp_path / "historial.csv"
    csv_ruta.write_text(
        "fecha,hora,duracion_s,importe\n2026-05-18,12:00:00,10,0.20\n2026-05-18,12:00:00,10,0.20\n",
        encoding="utf-8",
    )
    db_ruta = tmp_path / "taximetro.db"
    n = db.migrar_desde_csv(csv_ruta=csv_ruta, db_ruta=db_ruta)
    assert n == 1
    filas = db.listar_carreras(db_ruta)
    assert len(filas) == 1
