"""Tests del modelo OO Taximetro (Fase 3)."""

import time
from datetime import datetime

from taximetro import Taximetro, TARIFAS_POR_DEFECTO


class Reloj:
    def __init__(self, v=1000.0):
        self.v = v
    def __call__(self):
        return self.v
    def avanzar(self, s):
        self.v += s


def test_taximetro_flujo_basico():
    reloj = Reloj()
    t = Taximetro(tarifas=dict(TARIFAS_POR_DEFECTO), reloj=reloj, ahora=lambda: datetime(2026, 1, 1, 10, 0, 0))
    t.iniciar()
    reloj.avanzar(10)
    t.cambiar_estado("movimiento")
    reloj.avanzar(10)
    resumen = t.finalizar()
    assert resumen["importe"] == 0.70
    assert resumen["duracion_s"] == 20
    assert t.carrera is None


def test_taximetro_no_permite_doble_inicio():
    t = Taximetro(tarifas=dict(TARIFAS_POR_DEFECTO), reloj=Reloj())
    t.iniciar()
    try:
        t.iniciar()
        assert False, "debería fallar"
    except ValueError:
        pass


def test_taximetro_cambio_estado_invalido():
    t = Taximetro(tarifas=dict(TARIFAS_POR_DEFECTO), reloj=Reloj())
    t.iniciar()
    try:
        t.cambiar_estado("volando")
        assert False, "debería fallar"
    except ValueError:
        pass
