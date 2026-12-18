import builtins
import logging
from datetime import datetime

import taximetro


class FakeClock:
    def __init__(self, start=1000.0):
        self.now = start

    def monotonic(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class FakeDatetime:
    def __init__(self, fixed):
        self._fixed = fixed

    def now(self):
        return self._fixed

    def strftime(self, fmt):
        return self._fixed.strftime(fmt)


def run_cli(monkeypatch, capsys, inputs, tmp_path, *, dt=None, advance_plan=None):
    """Ejecuta main() aislando config/log/historial/auth y con reloj determinista."""
    config_path = tmp_path / "config.json"
    historial_path = tmp_path / "historial.csv"
    log_path = tmp_path / "taximetro.log"
    auth_path = tmp_path / "auth.json"

    monkeypatch.setattr(taximetro, "CONFIG", config_path)
    monkeypatch.setattr(taximetro, "HISTORIAL", historial_path)
    monkeypatch.setattr(taximetro, "LOG", log_path)
    monkeypatch.setattr(taximetro, "AUTH", auth_path)

    # Evitar bloqueo por autenticación en tests CLI existentes (US-08 se prueba aparte)
    monkeypatch.setattr(taximetro, "_autenticar_cli", lambda: True)

    # cargar_tarifas/guardar_carrera/carreras_de_hoy usan defaults enlazados al importar.
    def _cargar_tarifas(ruta=None):
        ruta = taximetro.CONFIG if ruta is None else ruta
        try:
            import json
            datos = json.loads(ruta.read_text(encoding="utf-8"))
            return {
                "tarifa_parado": float(datos["tarifa_parado"]),
                "tarifa_movimiento": float(datos["tarifa_movimiento"]),
            }
        except Exception:
            return dict(taximetro.TARIFAS_POR_DEFECTO)

    def _guardar_carrera(inicio, duracion, importe, ruta=None):
        ruta = taximetro.HISTORIAL if ruta is None else ruta
        return guardar_carrera_real(inicio, duracion, importe, ruta=ruta)

    def _carreras_de_hoy(ruta=None):
        ruta = taximetro.HISTORIAL if ruta is None else ruta
        return carreras_de_hoy_real(ruta=ruta)

    guardar_carrera_real = taximetro.guardar_carrera
    carreras_de_hoy_real = taximetro.carreras_de_hoy
    monkeypatch.setattr(taximetro, "cargar_tarifas", _cargar_tarifas)
    monkeypatch.setattr(taximetro, "guardar_carrera", _guardar_carrera)
    monkeypatch.setattr(taximetro, "carreras_de_hoy", _carreras_de_hoy)

    # Aislar logging: evitar handlers globales contaminando otros tests
    root = logging.getLogger()
    named = logging.getLogger("taximetro")
    old_root = root.handlers[:]
    old_named = named.handlers[:]
    old_root_level = root.level
    old_named_level = named.level
    for h in root.handlers[:]:
        root.removeHandler(h)
    for h in named.handlers[:]:
        named.removeHandler(h)

    clock = FakeClock(1000.0)
    monkeypatch.setattr(taximetro.time, "monotonic", clock.monotonic)
    if dt is None:
        dt = datetime(2026, 5, 18, 12, 0, 0)
    monkeypatch.setattr(taximetro, "datetime", FakeDatetime(dt))

    answers = iter(inputs)
    state = {"n": 0}

    def fake_input(prompt=""):
        n = state["n"]
        state["n"] += 1
        if advance_plan and n in advance_plan:
            clock.advance(advance_plan[n])
        try:
            return next(answers)
        except StopIteration:
            raise AssertionError("CLI pidió más entradas de las esperadas")

    monkeypatch.setattr(builtins, "input", fake_input)
    try:
        taximetro.main()
    finally:
        for h in root.handlers[:]:
            root.removeHandler(h)
            h.close()
        for h in named.handlers[:]:
            named.removeHandler(h)
            h.close()
        for h in old_root:
            root.addHandler(h)
        for h in old_named:
            named.addHandler(h)
        root.setLevel(old_root_level)
        named.setLevel(old_named_level)
    return capsys.readouterr().out, clock, historial_path


def test_flujo_basico_parado_y_total(monkeypatch, capsys, tmp_path):
    out, _, historial = run_cli(monkeypatch, capsys, ["i", "f", "s"], tmp_path)
    assert "Taxímetro digital" in out  # ayuda al arrancar
    assert "Carrera iniciada" in out
    assert "Total a cobrar: 0.00 €" in out
    assert "Hasta luego." in out
    assert historial.exists()


def test_flujo_mixto_parado_movimiento(monkeypatch, capsys, tmp_path):
    # avances antes de leer cada input: n=1 tras i, n=2 tras m, n=3 tras p
    out, _, _ = run_cli(
        monkeypatch, capsys, ["i", "m", "p", "f", "s"], tmp_path,
        advance_plan={1: 10, 2: 10, 3: 5},
    )
    # 10s parado (0.20) + 10s movimiento (0.50) + 5s parado (0.10) = 0.80
    assert "Total a cobrar: 0.80 €" in out


def test_no_permite_doble_inicio(monkeypatch, capsys, tmp_path):
    out, _, _ = run_cli(monkeypatch, capsys, ["i", "i", "f", "s"], tmp_path)
    assert "Ya hay una carrera en curso" in out


def test_no_finaliza_sin_carrera(monkeypatch, capsys, tmp_path):
    out, _, _ = run_cli(monkeypatch, capsys, ["f", "s"], tmp_path)
    assert "No hay ninguna carrera en curso" in out


def test_no_cambia_estado_sin_carrera(monkeypatch, capsys, tmp_path):
    out, _, _ = run_cli(monkeypatch, capsys, ["p", "m", "s"], tmp_path)
    assert out.count("Primero inicia una carrera") == 2


def test_no_sale_con_carrera_activa(monkeypatch, capsys, tmp_path):
    out, _, _ = run_cli(monkeypatch, capsys, ["i", "s", "f", "s"], tmp_path)
    assert "Finalízala con 'f' antes de salir" in out
    assert "Hasta luego." in out


def test_orden_desconocida(monkeypatch, capsys, tmp_path):
    out, _, _ = run_cli(monkeypatch, capsys, ["x", "s"], tmp_path)
    assert "Orden desconocida" in out


def test_ayuda_y_estado_repetido(monkeypatch, capsys, tmp_path):
    out, _, _ = run_cli(monkeypatch, capsys, ["i", "p", "a", "f", "s"], tmp_path)
    assert "El taxi ya está en estado 'parado'" in out
    # ayuda mostrada al inicio y al pedir 'a'
    assert out.count("i  iniciar carrera") >= 2


def test_encadena_carreras_reinicia_importe(monkeypatch, capsys, tmp_path):
    out, _, _ = run_cli(
        monkeypatch, capsys,
        ["i", "f", "i", "f", "s"],
        tmp_path,
        advance_plan={1: 10},  # solo la primera carrera acumula 10s parado
    )
    assert out.count("Carrera iniciada") == 2
    assert out.count("Carrera finalizada") == 2
    assert "Total a cobrar: 0.20 €" in out
    assert "Total a cobrar: 0.00 €" in out
