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
    if not password or len(password) < 4:
        raise ValueError("La contraseña debe tener al menos 4 caracteres")
    salt = os.urandom(16)
    datos = {
        "algoritmo": "pbkdf2_sha256",
        "iteraciones": ITERACIONES,
        "salt": base64.b64encode(salt).decode("ascii"),
        "hash": _hash_password(password, salt),
    }
    ruta.write_text(json.dumps(datos), encoding="utf-8")


def verificar_password(password: str, ruta: Path = AUTH_FILE) -> bool:
    """Verifica una contraseña contra el hash almacenado."""
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    salt = base64.b64decode(datos["salt"])
    iteraciones = int(datos.get("iteraciones", ITERACIONES))
    esperado = datos.get("hash", "")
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
        p1 = input_fn("Nueva contraseña (mínimo 4 caracteres): ").strip()
        p2 = input_fn("Repite la contraseña: ").strip()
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
        password = input_fn("Contraseña: ").strip()
        try:
            if verificar_password(password, ruta):
                print_fn("Acceso concedido.")
                return True
        except (OSError, ValueError, KeyError, json.JSONDecodeError):
            print_fn("Error leyendo la configuración de autenticación.")
            return False
        print_fn("Contraseña incorrecta.")
    print_fn("Demasiados intentos fallidos.")
    return False
