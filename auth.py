"""Autenticación segura para el taxímetro (Fase 3)."""

import base64
import hashlib
import hmac
import json
import os
from pathlib import Path

CARPETA = Path(__file__).parent
AUTH_FILE = CARPETA / "auth.json"
ITERACIONES = 200_000


def _hash_password(password: str, salt: bytes, iteraciones: int = ITERACIONES) -> str:
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iteraciones)
    return base64.b64encode(digest).decode("ascii")


def guardar_password(password: str, ruta: Path = AUTH_FILE) -> None:
    """Guarda una contraseña como hash PBKDF2+salt (nunca en texto plano)."""
    password = "" if password is None else str(password).strip()
    if len(password) < 4:
        raise ValueError("La contraseña debe tener al menos 4 caracteres")
    salt = os.urandom(16)
    datos = {
        "algoritmo": "pbkdf2_sha256",
        "iteraciones": ITERACIONES,
        "salt": base64.b64encode(salt).decode("ascii"),
        "hash": _hash_password(password, salt),
    }
    ruta = Path(ruta)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    tmp.write_text(json.dumps(datos), encoding="utf-8")
    os.replace(tmp, ruta)


def _cargar_auth(ruta: Path = AUTH_FILE) -> dict:
    datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    if not isinstance(datos, dict):
        raise ValueError("Formato de autenticación inválido")
    requerido = {"algoritmo", "iteraciones", "salt", "hash"}
    if not requerido.issubset(datos.keys()):
        raise ValueError("Configuración de autenticación incompleta")
    if datos.get("algoritmo") != "pbkdf2_sha256":
        raise ValueError("Algoritmo de autenticación no soportado")
    return datos


def verificar_password(password: str, ruta: Path = AUTH_FILE) -> bool:
    """Verifica una contraseña contra el hash almacenado."""
    datos = _cargar_auth(ruta)
    salt = base64.b64decode(datos["salt"])
    try:
        iteraciones = int(datos.get("iteraciones", ITERACIONES))
    except (TypeError, ValueError):
        raise ValueError("Iteraciones inválidas")
    if iteraciones <= 0:
        raise ValueError("Iteraciones inválidas")
    esperado = datos.get("hash", "")
    password = "" if password is None else str(password).strip()
    actual = _hash_password(password, salt, iteraciones)
    return hmac.compare_digest(actual, esperado)


def hay_password_configurada(ruta: Path = AUTH_FILE) -> bool:
    return Path(ruta).exists()


def configurar_password_inicial(ruta: Path = AUTH_FILE, input_fn=input, print_fn=print) -> bool:
    """Pide crear contraseña si no existe. Devuelve True si queda configurada."""
    if hay_password_configurada(ruta):
        return True
    print_fn("No hay contraseña configurada. Crea una para proteger el taxímetro.")
    while True:
        p1 = input_fn("Nueva contraseña (mínimo 4 caracteres): ")
        if p1 is None:
            print_fn("Configuración cancelada.")
            return False
        p2 = input_fn("Repite la contraseña: ")
        if p2 is None:
            print_fn("Configuración cancelada.")
            return False
        p1 = str(p1).strip()
        p2 = str(p2).strip()
        if p1 != p2:
            print_fn("Las contraseñas no coinciden. Inténtalo de nuevo.")
            continue
        try:
            guardar_password(p1, ruta)
        except ValueError as error:
            print_fn(str(error))
            continue
        print_fn("Contraseña guardada.")
        return True


def autenticar(ruta: Path = AUTH_FILE, input_fn=input, print_fn=print, max_intentos: int = 3) -> bool:
    """Solicita contraseña. Devuelve True si se autentica."""
    if not hay_password_configurada(ruta):
        return configurar_password_inicial(ruta, input_fn=input_fn, print_fn=print_fn)
    for _ in range(max_intentos):
        password = input_fn("Contraseña: ")
        if password is None:
            print_fn("Autenticación cancelada.")
            return False
        try:
            if verificar_password(str(password).strip(), ruta):
                print_fn("Acceso concedido.")
                return True
        except (OSError, ValueError, KeyError, json.JSONDecodeError, TypeError):
            print_fn("Error leyendo la configuración de autenticación.")
            return False
        print_fn("Contraseña incorrecta.")
    print_fn("Demasiados intentos fallidos.")
    return False
