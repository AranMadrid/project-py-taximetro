"""Tests de autenticación segura (Fase 3)."""

import json

import auth


def test_guardar_y_verificar_password(tmp_path):
    ruta = tmp_path / "auth.json"
    auth.guardar_password("secreta123", ruta)
    assert ruta.exists()
    assert auth.verificar_password("secreta123", ruta) is True
    assert auth.verificar_password("otra", ruta) is False


def test_password_no_se_guarda_en_texto_plano(tmp_path):
    ruta = tmp_path / "auth.json"
    auth.guardar_password("secreta123", ruta)
    contenido = ruta.read_text(encoding="utf-8")
    assert "secreta123" not in contenido
    datos = json.loads(contenido)
    assert "hash" in datos
    assert "salt" in datos
    assert datos["algoritmo"] == "pbkdf2_sha256"


def test_configurar_password_inicial(tmp_path):
    ruta = tmp_path / "auth.json"
    entradas = iter(["1234", "1234"])
    mensajes = []
    ok = auth.configurar_password_inicial(ruta, input_fn=lambda p: next(entradas), print_fn=mensajes.append)
    assert ok is True
    assert auth.hay_password_configurada(ruta)


def test_autenticar_falla_tras_3_intentos(tmp_path):
    ruta = tmp_path / "auth.json"
    auth.guardar_password("secreta123", ruta)
    entradas = iter(["mala1", "mala2", "mala3"])
    mensajes = []
    ok = auth.autenticar(ruta, input_fn=lambda p: next(entradas), print_fn=mensajes.append, max_intentos=3)
    assert ok is False


def test_configuracion_cancelada(tmp_path):
    ruta = tmp_path / "auth.json"
    ok = auth.configurar_password_inicial(ruta, input_fn=lambda p: None, print_fn=lambda m: None)
    assert ok is False
    assert not ruta.exists()


def test_autenticacion_cancelada(tmp_path):
    ruta = tmp_path / "auth.json"
    auth.guardar_password("secreta123", ruta)
    ok = auth.autenticar(ruta, input_fn=lambda p: None, print_fn=lambda m: None)
    assert ok is False


def test_rechaza_password_corta_o_espacios(tmp_path):
    ruta = tmp_path / "auth.json"
    for mala in ["", "   ", "123"]:
        try:
            auth.guardar_password(mala, ruta)
            assert False, "debería rechazar"
        except ValueError:
            pass


def test_verificar_schema_invalido(tmp_path):
    ruta = tmp_path / "auth.json"
    ruta.write_text("{}", encoding="utf-8")
    try:
        auth.verificar_password("x", ruta)
        assert False, "debería fallar"
    except ValueError:
        pass
"""Extra tests auth."""

import json
import auth


def test_verificar_rechaza_iteraciones_invalidas(tmp_path):
    ruta = tmp_path / "auth.json"
    auth.guardar_password("secreta123", ruta)
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    datos["iteraciones"] = 0
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    try:
        auth.verificar_password("secreta123", ruta)
        assert False
    except ValueError:
        pass


def test_no_deja_tmp_al_guardar(tmp_path):
    ruta = tmp_path / "auth.json"
    auth.guardar_password("secreta123", ruta)
    assert not (tmp_path / "auth.json.tmp").exists()
