"""Test de bloqueo por autenticación en CLI (US-08)."""

import logging
from datetime import datetime

import taximetro


def test_cli_requiere_autenticacion(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(taximetro, "CONFIG", tmp_path / "config.json")
    monkeypatch.setattr(taximetro, "HISTORIAL", tmp_path / "historial.csv")
    monkeypatch.setattr(taximetro, "LOG", tmp_path / "taximetro.log")
    monkeypatch.setattr(taximetro, "AUTH", tmp_path / "auth.json")

    root = logging.getLogger()
    named = logging.getLogger("taximetro")
    for h in root.handlers[:]:
        root.removeHandler(h)
    for h in named.handlers[:]:
        named.removeHandler(h)

    # simular autenticación fallida
    monkeypatch.setattr(taximetro, "_autenticar_cli", lambda: False)
    taximetro.main()
    out = capsys.readouterr().out
    assert "Introduce una orden" not in out
    assert "Taxímetro digital" not in out
