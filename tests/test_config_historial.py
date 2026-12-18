import csv
import json
from datetime import datetime

import taximetro


def test_cargar_tarifas_desde_config_valida(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"tarifa_parado": 0.03, "tarifa_movimiento": 0.06}), encoding="utf-8")
    tarifas = taximetro.cargar_tarifas(cfg)
    assert tarifas == {"tarifa_parado": 0.03, "tarifa_movimiento": 0.06}


def test_cargar_tarifas_fallback_si_no_existe(tmp_path):
    tarifas = taximetro.cargar_tarifas(tmp_path / "no_existe.json")
    assert tarifas == taximetro.TARIFAS_POR_DEFECTO


def test_cargar_tarifas_fallback_si_json_invalido(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text("{malo", encoding="utf-8")
    tarifas = taximetro.cargar_tarifas(cfg)
    assert tarifas == taximetro.TARIFAS_POR_DEFECTO


def test_cargar_tarifas_fallback_si_faltan_claves(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"tarifa_parado": 0.02}), encoding="utf-8")
    tarifas = taximetro.cargar_tarifas(cfg)
    assert tarifas == taximetro.TARIFAS_POR_DEFECTO


def test_cargar_tarifas_fallback_si_valores_negativos(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"tarifa_parado": -1, "tarifa_movimiento": 0.05}), encoding="utf-8")
    tarifas = taximetro.cargar_tarifas(cfg)
    assert tarifas == taximetro.TARIFAS_POR_DEFECTO


def test_cargar_tarifas_fallback_si_valor_cero(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"tarifa_parado": 0, "tarifa_movimiento": 0.05}), encoding="utf-8")
    tarifas = taximetro.cargar_tarifas(cfg)
    assert tarifas == taximetro.TARIFAS_POR_DEFECTO


def test_cargar_tarifas_fallback_si_valor_no_numerico(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"tarifa_parado": "abc", "tarifa_movimiento": 0.05}), encoding="utf-8")
    tarifas = taximetro.cargar_tarifas(cfg)
    assert tarifas == taximetro.TARIFAS_POR_DEFECTO


def test_cargar_tarifas_fallback_si_valor_infinito(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text('{"tarifa_parado": 1e309, "tarifa_movimiento": 0.05}', encoding="utf-8")
    tarifas = taximetro.cargar_tarifas(cfg)
    assert tarifas == taximetro.TARIFAS_POR_DEFECTO


def test_guardar_carrera_crea_csv_con_cabecera(tmp_path):
    ruta = tmp_path / "historial.csv"
    taximetro.guardar_carrera(datetime(2026, 5, 18, 12, 30, 5), 12.2, 0.5, ruta=ruta)
    with open(ruta, newline="", encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    assert len(filas) == 1
    assert filas[0]["fecha"] == "2026-05-18"
    assert filas[0]["hora"] == "12:30:05"
    assert filas[0]["duracion_s"] == "12"
    assert filas[0]["importe"] == "0.50"


def test_guardar_carrera_anade_sin_duplicar_cabecera(tmp_path):
    ruta = tmp_path / "historial.csv"
    taximetro.guardar_carrera(datetime(2026, 5, 18, 12, 0, 0), 10, 0.2, ruta=ruta)
    taximetro.guardar_carrera(datetime(2026, 5, 18, 12, 1, 0), 20, 0.7, ruta=ruta)
    contenido = ruta.read_text(encoding="utf-8")
    assert contenido.count("fecha,hora,duracion_s,importe") == 1
    with open(ruta, newline="", encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    assert len(filas) == 2


def test_carreras_de_hoy_filtra_por_fecha(tmp_path, monkeypatch):
    ruta = tmp_path / "historial.csv"
    taximetro.guardar_carrera(datetime(2026, 5, 17, 23, 59, 59), 10, 0.2, ruta=ruta)
    taximetro.guardar_carrera(datetime(2026, 5, 18, 0, 0, 1), 20, 0.5, ruta=ruta)

    class FakeDatetime:
        @staticmethod
        def now():
            return datetime(2026, 5, 18, 9, 0, 0)

        @staticmethod
        def strptime(value, fmt):
            return datetime.strptime(value, fmt)

    monkeypatch.setattr(taximetro, "datetime", FakeDatetime)
    filas = taximetro.carreras_de_hoy(ruta)
    assert len(filas) == 1
    assert filas[0]["hora"] == "00:00:01"
    assert filas[0]["importe"] == "0.50"


def test_carreras_de_hoy_archivo_inexistente(tmp_path):
    assert taximetro.carreras_de_hoy(tmp_path / "no.csv") == []


def test_carreras_de_hoy_ignora_filas_invalidas(tmp_path, monkeypatch):
    ruta = tmp_path / "historial.csv"
    ruta.write_text(
        "fecha,hora,duracion_s,importe\n"
        "2026-05-18,10:00:00,10,0.20\n"
        "2026-05-18,10:05:00,,malo\n"
        "2026-05-18,10:06:00,5,0.10\n",
        encoding="utf-8",
    )

    class FakeDatetime:
        @staticmethod
        def now():
            return datetime(2026, 5, 18, 9, 0, 0)

        @staticmethod
        def strptime(value, fmt):
            return datetime.strptime(value, fmt)

    monkeypatch.setattr(taximetro, "datetime", FakeDatetime)
    filas = taximetro.carreras_de_hoy(ruta)
    assert len(filas) == 2
    assert [f["hora"] for f in filas] == ["10:00:00", "10:06:00"]
import csv
from datetime import datetime

import taximetro


def test_carreras_de_hoy_ignora_valores_no_finitos_y_negativos(tmp_path, monkeypatch):
    ruta = tmp_path / "historial.csv"
    ruta.write_text(
        "fecha,hora,duracion_s,importe\n"
        "2026-05-18,10:00:00,10,0.20\n"
        "2026-05-18,10:05:00,5,inf\n"
        "2026-05-18,10:06:00,-1,0.10\n"
        "2026-05-18,10:07:00,5,0.30\n",
        encoding="utf-8",
    )

    class FakeDatetime:
        @staticmethod
        def now():
            return datetime(2026, 5, 18, 9, 0, 0)

        @staticmethod
        def strptime(value, fmt):
            return datetime.strptime(value, fmt)

    monkeypatch.setattr(taximetro, "datetime", FakeDatetime)
    filas = taximetro.carreras_de_hoy(ruta)
    assert [f["hora"] for f in filas] == ["10:00:00", "10:07:00"]
