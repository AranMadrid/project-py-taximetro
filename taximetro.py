"""Módulo principal del taxímetro (CLI + lógica de dominio)."""

# importamos librerías necesarias
import time
# permite crear registros de eventos que ocurren durante la ejecución del programa
import logging
# PASO 2: Importamos json para leer las tarifas del archivo
import json
# PASO 2: Importamos Path para encontrar los archivos
from pathlib import Path
# PASO 3: Importamos csv para guardar las carreras en un archivo parecido a una tabla
# PASO 3: Cada carrera ocupará una fila y los datos estarán separados por comas
import csv
import math

# PASO 3: Importamos datetime para saber el día y la hora exactos
from datetime import datetime


# Creamos un logger (como una libreta) para registrar lo que ocurre en el taxímetro
log = logging.getLogger("taximetro")


# creamos constantes para las tarifas por defecto del taxímetro
TARIFAS_POR_DEFECTO = {
    "tarifa_parado": 0.02,
    "tarifa_movimiento": 0.05
}


# Creamos constantes para las tarifas que se van a usar en el programa
CARPETA = Path(__file__).parent

# configuramos las tarifas por defecto para el taxímetro
CONFIG = CARPETA / "config.json"
LOG = CARPETA / "taximetro.log"
AUTH = CARPETA / "auth.json"

# PASO 3: Indicamos dónde se guardará el historial de carreras
# PASO 3: El archivo historial.csv estará en la misma carpeta que taximetro.py
HISTORIAL = CARPETA / "historial.csv"


AYUDA = """
Taxímetro digital
 i  iniciar carrera (empieza PARADO)
 p  el taxi está parado
 m  el taxi está en movimiento
 f  finalizar la carrera y ver el total
 h  historial de carreras de hoy
 a  ver esta ayuda
 s  salir
"""


class Taximetro:
    """Modelo OO de dominio para una carrera de taxímetro."""

    def __init__(self, tarifas=None, reloj=time.monotonic, ahora=datetime.now):
        self.tarifas = tarifas or dict(TARIFAS_POR_DEFECTO)
        self.reloj = reloj
        self.ahora = ahora
        self.carrera = None

    def iniciar(self):
        if self.carrera is not None:
            raise ValueError("Ya hay una carrera en curso")
        ahora_mono = self.reloj()
        self.carrera = {
            "estado": "parado",
            "desde": ahora_mono,
            "importe": 0.0,
            "inicio": self.ahora(),
            "inicio_mono": ahora_mono,
        }
        return self.carrera

    @property
    def en_carrera(self):
        return self.carrera is not None

    @property
    def estado(self):
        return None if self.carrera is None else self.carrera["estado"]

    @property
    def importe_actual(self):
        if self.carrera is None:
            return 0.0
        segundos = self.reloj() - self.carrera["desde"]
        return self.carrera["importe"] + importe_tramo(segundos, self.carrera["estado"], self.tarifas)

    def cambiar_estado(self, nuevo_estado):
        if self.carrera is None:
            raise ValueError("No hay carrera en curso")
        if nuevo_estado not in ("parado", "movimiento"):
            raise ValueError("Estado inválido")
        if self.carrera["estado"] == nuevo_estado:
            raise ValueError(f"El taxi ya está en estado '{nuevo_estado}'")
        self._cerrar_tramo()
        self.carrera["estado"] = nuevo_estado
        return self.carrera

    def _cerrar_tramo(self):
        ahora = self.reloj()
        segundos = ahora - self.carrera["desde"]
        self.carrera["importe"] += importe_tramo(segundos, self.carrera["estado"], self.tarifas)
        self.carrera["desde"] = ahora

    def finalizar(self):
        if self.carrera is None:
            raise ValueError("No hay carrera en curso")
        self._cerrar_tramo()
        resumen = {
            "inicio": self.carrera["inicio"],
            "duracion_s": round(self.reloj() - self.carrera["inicio_mono"]),
            "importe": self.carrera["importe"],
            "estado": self.carrera["estado"],
        }
        self.carrera = None
        return resumen


# PASO 2: Creamos una función para leer las tarifas del JSON
def cargar_tarifas(ruta=CONFIG):
    try:
        # PASO 2: Leemos el archivo y convertimos su contenido en un diccionario
        datos = json.loads(ruta.read_text(encoding="utf-8"))

        # PASO 2: Guardamos las tarifas como números decimales
        tarifas = {
            "tarifa_parado": float(datos["tarifa_parado"]),
            "tarifa_movimiento": float(datos["tarifa_movimiento"])
        }

        # Validamos que las tarifas sean números finitos y positivos
        for nombre, valor in tarifas.items():
            if not math.isfinite(valor) or valor <= 0:
                raise ValueError(f"{nombre} debe ser un número positivo")

        # PASO 2: Registramos que hemos leído las tarifas correctamente
        log.info("Tarifas cargadas de %s: %s", ruta, tarifas)

        # PASO 2: Devolvemos las tarifas
        return tarifas

    # PASO 2: Si el archivo falta, está mal escrito o tiene datos incorrectos
    except (OSError, KeyError, ValueError, TypeError) as error:

        # PASO 2: Guardamos un aviso en el log
        log.warning(
            "No se pudo leer %s (%s); uso tarifas por defecto",
            ruta, error
        )

        # PASO 2: Usamos una copia de las tarifas originales
        return dict(TARIFAS_POR_DEFECTO)


# Creamos esta función para que el taxímetro sepa cuánto tiene que cobrar por cada segundo
# PASO 2: Añadimos las tarifas que hemos leído del archivo
# PASO 5: Ahora esta función sustituye a tarifa() del paso anterior
# PASO 5: Recibe los segundos, el estado del taxi y las tarifas
# PASO 5: Multiplica el tiempo por el precio de cada segundo
# PASO 5: No utiliza el reloj, no abre archivos y no muestra mensajes
def importe_tramo(segundos, estado, tarifas):

    # PASO 5: Comprobamos que los segundos no sean negativos
    # PASO 5: Si lo son, lanzamos un error porque el tiempo no puede ser negativo
    if segundos < 0:
        raise ValueError("Los segundos no pueden ser negativos")

    # Si el taxi está parado, devolvemos la tarifa de parada
    if estado == "parado":
        # PASO 2: Buscamos la tarifa de parada en el diccionario
        # PASO 5: Multiplicamos los segundos por esa tarifa
        return segundos * tarifas["tarifa_parado"]

    else:
        # Si el taxi no está parado, devolvemos la tarifa de movimiento
        # PASO 2: Buscamos la tarifa de movimiento en el diccionario
        # PASO 5: Multiplicamos los segundos por esa tarifa
        return segundos * tarifas["tarifa_movimiento"]


# creamos la funcion para cerrar el tramo de la carrera y calcular el importe
# PASO 2: Añadimos las tarifas para poder calcular el precio
def cerrar_tramo(carrera, tarifas):

    # Calculamos el tiempo transcurrido desde que se inició el tramo.
    ahora = time.monotonic()

    # Calculamos los segundos transcurridos desde el inicio del tramo
    segundos = ahora - carrera["desde"]

    # calculamos el coste del tramo multiplicando los segundos por la tarifa correspondiente al estado del taxi
    # PASO 2: Utilizamos las tarifas del diccionario
    # PASO 5: Ahora usamos importe_tramo() para hacer el cálculo
    # PASO 5: Le pasamos el tiempo, si el taxi está parado o en movimiento, y las tarifas
    coste = importe_tramo(segundos, carrera["estado"], tarifas)

    # Sumamos el coste del tramo al importe acumulado de la carrera
    carrera["importe"] += coste

    # Actualizamos el momento de inicio del siguiente tramo
    carrera["desde"] = ahora


# PASO 3: Esta función guarda una carrera cuando el cliente termina su viaje
# PASO 3: Recibe tres datos:
# PASO 3: inicio = día y hora en los que comenzó la carrera
# PASO 3: duracion = cuánto duró la carrera en segundos
# PASO 3: importe = dinero total que debe pagar el cliente
# PASO 3: ruta = archivo donde queremos guardar esos datos
def guardar_carrera(inicio, duracion, importe, ruta=HISTORIAL):

    # PASO 3: Comprobamos si todavía no existe el archivo del historial
    # PASO 3: exists() pregunta si un archivo existe
    # PASO 3: not significa lo contrario, es decir, que NO existe
    # PASO 3: Si no existe, nuevo será True; si existe, será False
    nuevo = not Path(ruta).exists()

    # PASO 3: Abrimos el archivo para escribir la carrera
    # PASO 3: "a" significa añadir datos al final SIN borrar los anteriores
    # PASO 3: newline="" evita que aparezcan filas vacías extra en Windows
    # PASO 3: encoding="utf-8" permite guardar correctamente los caracteres
    # PASO 3: with cierra automáticamente el archivo cuando terminamos
    with open(ruta, "a", newline="", encoding="utf-8") as fichero:

        # PASO 3: Preparamos una herramienta que escribe filas separadas por comas
        escritor = csv.writer(fichero)

        # PASO 3: Si el archivo es nuevo, escribimos los nombres de las columnas
        # PASO 3: Esto se llama cabecera y solo debe aparecer una vez
        if nuevo:
            escritor.writerow([
                "fecha",
                "hora",
                "duracion_s",
                "importe"
            ])

        # PASO 3: Ahora añadimos una fila con los datos de la carrera
        # PASO 3: strftime convierte la fecha y la hora al formato que necesitamos
        # PASO 3: %Y-%m-%d significa año-mes-día
        # PASO 3: %H:%M:%S significa hora:minuto:segundo
        # PASO 3: round redondea la duración a segundos enteros
        # PASO 3: :.2f muestra el precio con dos decimales, por ejemplo 0.20
        escritor.writerow([
            inicio.strftime("%Y-%m-%d"),
            inicio.strftime("%H:%M:%S"),
            round(duracion),
            f"{importe:.2f}"
        ])


# PASO 4: Esta función busca las carreras que hemos hecho hoy
# PASO 4: Devuelve una lista con las carreras encontradas
# PASO 4: No muestra nada en pantalla, solo busca y devuelve los datos
def carreras_de_hoy(ruta=HISTORIAL):

    # PASO 4: Creamos una lista vacía donde guardaremos las carreras de hoy
    carreras = []

    # PASO 4: Comprobamos si existe el archivo historial.csv
    # PASO 4: Si no existe, devolvemos la lista vacía para evitar un error
    if not Path(ruta).exists():
        return carreras

    # PASO 4: Averiguamos la fecha de hoy
    # PASO 4: La escribimos como año-mes-día, igual que en el CSV
    hoy = datetime.now().strftime("%Y-%m-%d")

    try:
        # PASO 4: Abrimos el archivo para leer las carreras guardadas
        # PASO 4: newline="" evita problemas con los saltos de línea
        # PASO 4: with cerrará el archivo automáticamente cuando terminemos
        with open(ruta, newline="", encoding="utf-8") as fichero:

            # PASO 4: DictReader lee cada fila como un diccionario
            # PASO 4: Usa los nombres de la cabecera para identificar los datos
            # PASO 4: Por ejemplo, fila["hora"] contiene la hora de una carrera
            lector = csv.DictReader(fichero)

            # PASO 4: Recorremos las carreras guardadas, una por una
            for n_fila, fila in enumerate(lector, start=2):
                try:
                    # PASO 4: Comparamos la fecha de la carrera con la fecha de hoy
                    # PASO 4: Si coinciden, significa que la carrera se hizo hoy
                    if fila.get("fecha") == hoy:
                        fecha = fila.get("fecha")
                        hora = fila.get("hora")
                        duracion = fila.get("duracion_s")
                        importe = fila.get("importe")
                        # Validamos campos mínimos para evitar errores al mostrar
                        if not all([fecha, hora, duracion, importe]):
                            raise ValueError("fila incompleta")
                        importe_val = float(importe)
                        duracion_val = float(duracion)
                        if (not math.isfinite(importe_val) or not math.isfinite(duracion_val)
                                or importe_val < 0 or duracion_val < 0):
                            raise ValueError("valores numéricos inválidos")
                        int(duracion_val)

                        # PASO 4: Añadimos esa carrera a nuestra lista
                        carreras.append(fila)
                except (KeyError, TypeError, ValueError, OverflowError, ArithmeticError) as error:
                    log.warning("Fila inválida en historial %s (línea %s): %s", ruta, n_fila, error)
                    continue
    except (OSError, csv.Error) as error:
        log.warning("No se pudo leer historial %s (%s)", ruta, error)
        return carreras

    # PASO 4: Devolvemos todas las carreras que hemos encontrado
    # PASO 4: Si no hay ninguna de hoy, devolvemos una lista vacía
    return carreras


# Creamos una función para configurar el logger
def configurar_log():
    logging.basicConfig(
        # PASO 2: Guardamos el log en la misma carpeta del programa
        filename=LOG,
        level=logging.INFO,
        encoding="utf-8",
        format="%(asctime)s %(levelname)s %(message)s"
    )


def _autenticar_cli():
    """Autentica al usuario para usar el CLI (US-08)."""
    try:
        from auth import autenticar
    except Exception as error:
        log.error("No se pudo cargar el módulo de autenticación: %s", error)
        print("Error: no se pudo cargar la autenticación.")
        return False
    return autenticar(ruta=AUTH)


# Creamos la función principal
def main():

    # Configuramos el logger para que registre los eventos en un archivo
    configurar_log()

    # Registramos un mensaje de información indicando que el taxímetro ha arrancado
    log.info("Arranque del taxímetro")

    if not _autenticar_cli():
        log.warning("Acceso denegado o autenticación cancelada")
        return

    # PASO 2: Cargamos las tarifas una sola vez al iniciar el programa
    tarifas = cargar_tarifas()

    # Mostramos la ayuda al iniciar el programa
    print(AYUDA)

    carrera = None

    # None significa que todavía no hay ninguna carrera iniciada
    # Creamos un bucle para pedir órdenes al conductor
    # strip() quita los espacios al inicio y al final
    # lower() convierte las letras a minúsculas
    while True:

        orden = input("Introduce una orden: ").strip().lower()

        if orden == "i":

            # Comprobamos si ya hay una carrera iniciada
            # is not None significa que ya existe una carrera
            if carrera is not None:

                # Si ya hay una, avisamos de que primero debe terminarla
                print("Ya hay una carrera en curso. Finalízala con 'f'.")

                # Volvemos a pedir una orden sin borrar la carrera
                # continue hace que el programa vuelva al principio del while
                continue

            # Si no hay ninguna carrera, empezamos una nueva
            carrera = {
                "estado": "parado",
                "desde": time.monotonic(),
                "importe": 0.0,

                # PASO 3: Guardamos la fecha y la hora reales de inicio
                # PASO 3: datetime.now() nos dice qué día y a qué hora empieza el viaje
                # PASO 3: Estos datos aparecerán después en historial.csv
                "inicio": datetime.now(),

                # PASO 3: Ponemos en marcha un cronómetro para toda la carrera
                # PASO 3: time.monotonic() nos permite medir los segundos transcurridos
                # PASO 3: Este valor no cambia hasta que termina la carrera
                # PASO 3: Es distinto de "desde", que cambia cada vez que el taxi cambia de estado
                "inicio_mono": time.monotonic()
            }

            # Registramos un mensaje de información indicando que se ha iniciado una carrera
            log.info("Carrera iniciada")

            # Mostramos un mensaje indicando que la carrera ha comenzado y que el taxi está parado
            print("Carrera iniciada. El taxi está PARADO.")

        # Si la orden es "s", nos despedimos y salimos del bucle
        elif orden == "s":

            # Comprobamos si todavía hay una carrera sin terminar
            # Si la hay, avisamos de que primero debemos terminarla
            if carrera is not None:

                # Si la hay, avisamos de que primero debemos terminarla
                print("Hay una carrera en curso. Finalízala con 'f' antes de salir.")

                # Volvemos a pedir otra orden sin cerrar el programa
                continue

            # Registramos un mensaje de información indicando que el taxímetro se ha cerrado
            log.info("Cierre del taxímetro")

            print("Hasta luego.")
            break

        # Si la orden es "a", mostramos la ayuda
        elif orden == "a":
            print(AYUDA)

        # PASO 4: Si escribimos "h", mostramos las carreras de hoy
        elif orden == "h":

            # PASO 4: Llamamos a la función que busca las carreras de hoy
            # PASO 4: Guardamos su resultado en una lista
            carreras = carreras_de_hoy()

            # PASO 4: Si la lista está vacía, no hay carreras de hoy
            # PASO 4: Esto también funciona si todavía no existe historial.csv
            if not carreras:
                print("Hoy no hay carreras registradas.")

            else:
                # PASO 4: Empezamos el total del día en cero euros
                total = 0.0

                # PASO 4: Recorremos las carreras de hoy, una por una
                for fila in carreras:

                    # PASO 4: El CSV guarda todos los datos como texto
                    # PASO 4: Convertimos el importe a float para poder sumarlo
                    importe = float(fila["importe"])

                    # PASO 4: Sumamos el importe de esta carrera al total
                    total += importe

                    # PASO 4: Mostramos la hora, los segundos y el precio
                    # PASO 4: >5 alinea la duración a la derecha en 5 espacios
                    # PASO 4: >8.2f alinea el precio en 8 espacios y muestra dos decimales
                    # PASO 4: Los espacios permiten que las columnas queden ordenadas
                    print(
                        f"  {fila['hora']}  "
                        f"{fila['duracion_s']:>5} s  "
                        f"{importe:>8.2f} €"
                    )

                # PASO 4: Mostramos la suma de todas las carreras de hoy
                # PASO 4: :.2f hace que siempre aparezcan dos decimales
                print(f"  Total del día: {total:.2f} €")

        # Si la orden es "p" o "m", cambiamos el estado del taxi entre parado y movimiento
        elif orden in ("p", "m"):

            # Comprobamos si todavía no hay ninguna carrera iniciada
            # is None significa que no existe ninguna carrera
            if carrera is None:

                # Avisamos de que primero tenemos que iniciar una carrera
                print("Primero inicia una carrera con 'i'.")

                # Volvemos a pedir otra orden sin hacer ningún cambio
                continue

            # Guardamos el estado que corresponde a la letra introducida
            # Si pulsamos "m", será movimiento; si pulsamos "p", será parado
            estado_nuevo = "movimiento" if orden == "m" else "parado"

            # Comprobamos si el taxi ya está en ese mismo estado
            if carrera["estado"] == estado_nuevo:

                # Si ya está en ese estado, mostramos un aviso
                print(f"El taxi ya está en estado '{estado_nuevo}'.")

                # No cambiamos nada y volvemos a pedir una orden
                continue

            # Cobramos el tramo anterior antes de cambiar el estado
            # PASO 2: Pasamos las tarifas para calcular el tramo
            cerrar_tramo(carrera, tarifas)

            # Cambiamos el estado según la orden introducida
            carrera["estado"] = "movimiento" if orden == "m" else "parado"

            # Registramos un mensaje de información indicando el cambio de estado y el importe acumulado
            log.info(
                "Cambio de estado a %s (%.2f € acumulados)",
                carrera["estado"],
                carrera["importe"]
            )

            # Mostramos el estado del taxi y el importe acumulado
            print(f"Estado: {carrera['estado'].upper()}. Llevas {carrera['importe']:.2f} €.")

        # Si escribimos "f", queremos terminar la carrera
        elif orden == "f":

            # Comprobamos si hay alguna carrera que podamos finalizar
            if carrera is None:

                # Si no hay carrera, mostramos un aviso
                print("No hay ninguna carrera en curso.")

                # Volvemos a pedir otra orden sin hacer ningún cambio
                continue

            # Calculamos lo que falta por cobrar y lo sumamos al total
            # PASO 2: Pasamos las tarifas para calcular el último tramo
            cerrar_tramo(carrera, tarifas)

            # PASO 3: Calculamos cuánto ha durado toda la carrera
            # PASO 3: Restamos el tiempo de inicio al tiempo actual
            # PASO 3: round convierte el resultado en segundos enteros redondeados
            duracion = round(time.monotonic() - carrera["inicio_mono"])

            # PASO 3: Llamamos a la función que guarda la carrera en historial.csv
            # PASO 3: Le pasamos cuándo empezó, cuánto duró y cuánto costó
            guardada = True
            try:
                guardar_carrera(
                    carrera["inicio"],
                    duracion,
                    carrera["importe"]
                )
            except OSError as error:
                guardada = False
                log.error("No se pudo guardar la carrera: %s", error)
                print("Aviso: no se pudo guardar la carrera en el historial.")

            # Registramos un mensaje de información indicando que la carrera ha finalizado y el importe total
            # PASO 3: Ahora el log también dice que la carrera se ha guardado
            # PASO 3: %d muestra la duración como un número entero
            # PASO 3: %.2f muestra el precio con dos decimales
            if guardada:
                log.info(
                    "Carrera guardada: %d s, %.2f €",
                    duracion,
                    carrera["importe"]
                )
            else:
                log.info(
                    "Carrera finalizada sin guardar: %d s, %.2f €",
                    duracion,
                    carrera["importe"]
                )

            # Mostramos cuánto tiene que pagar el cliente
            print(f"Carrera finalizada. Total a cobrar: {carrera['importe']:.2f} €")

            # Indicamos que ya no hay carrera para poder empezar otra
            carrera = None

        # Si no reconocemos la orden, mostramos un mensaje de error
        else:

            # Registramos un mensaje de advertencia indicando que se ha introducido una orden desconocida
            log.warning("Orden desconocida: %r", orden)

            # Mostramos un mensaje indicando que la orden no es válida y recordamos que se puede ver la ayuda con "a"
            print("Orden desconocida. Escribe 'a' para ver la ayuda.")


# Ejecutamos la función principal al iniciar el programa
if __name__ == "__main__":
    main()
