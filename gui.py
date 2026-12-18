"""GUI Tkinter para el taxímetro (Fase 3).

Interfaz no bloqueante: usa after() para refrescar el importe en tiempo real.
"""

import logging
import tkinter as tk
from tkinter import messagebox, simpledialog

from auth import autenticar, hay_password_configurada
from taximetro import Taximetro, cargar_tarifas, configurar_log, guardar_carrera

log = logging.getLogger("taximetro")


class TaximetroGUI:
    def __init__(self, root, app: Taximetro, historial_ruta=None):
        self.root = root
        self.app = app
        self.historial_ruta = historial_ruta
        self.root.title("TaxiTech - Taxímetro")
        self.root.geometry("560x440")

        self.estado_var = tk.StringVar(value="SIN CARRERA")
        self.importe_var = tk.StringVar(value="0.00 €")
        self.mensaje_var = tk.StringVar(value="Pulsa Iniciar carrera para comenzar.")

        self._construir_ui()
        self._refrescar()

    def _construir_ui(self):
        tk.Label(self.root, text="Taxímetro digital", font=("Arial", 22, "bold")).pack(pady=10)
        self.lbl_estado = tk.Label(self.root, textvariable=self.estado_var, font=("Arial", 20, "bold"), fg="#0b5394")
        self.lbl_estado.pack(pady=8)
        tk.Label(self.root, textvariable=self.importe_var, font=("Arial", 40, "bold")).pack(pady=10)
        tk.Label(self.root, textvariable=self.mensaje_var, font=("Arial", 12), wraplength=500).pack(pady=8)

        botones = tk.Frame(self.root)
        botones.pack(pady=15, fill="x")
        acciones = [
            ("Iniciar carrera", self.iniciar, 0, 0),
            ("Parado", self.poner_parado, 0, 1),
            ("Movimiento", self.poner_movimiento, 1, 0),
            ("Finalizar", self.finalizar, 1, 1),
        ]
        for texto, cmd, fila, col in acciones:
            tk.Button(
                botones, text=texto, command=cmd, width=16, height=2,
                font=("Arial", 13, "bold"), bg="#f3f3f3"
            ).grid(row=fila, column=col, padx=10, pady=10, sticky="nsew")
        botones.grid_columnconfigure(0, weight=1)
        botones.grid_columnconfigure(1, weight=1)

    def iniciar(self):
        try:
            self.app.iniciar()
            self.mensaje_var.set("Carrera iniciada. El taxi está PARADO.")
            log.info("GUI: carrera iniciada")
        except ValueError as e:
            messagebox.showwarning("Taxímetro", str(e))

    def poner_parado(self):
        self._cambiar("parado")

    def poner_movimiento(self):
        self._cambiar("movimiento")

    def _cambiar(self, estado):
        try:
            self.app.cambiar_estado(estado)
            self.mensaje_var.set(f"Estado: {estado.upper()}.")
            log.info("GUI: cambio de estado a %s (%.2f €)", estado, self.app.carrera["importe"])
        except ValueError as e:
            messagebox.showwarning("Taxímetro", str(e))

    def finalizar(self):
        try:
            resumen = self.app.finalizar()
        except ValueError as e:
            messagebox.showwarning("Taxímetro", str(e))
            return
        guardada = True
        try:
            kwargs = {"ruta": self.historial_ruta} if self.historial_ruta else {}
            guardar_carrera(resumen["inicio"], resumen["duracion_s"], resumen["importe"], **kwargs)
            log.info("GUI: carrera guardada: %d s, %.2f €", resumen["duracion_s"], resumen["importe"])
        except OSError as error:
            guardada = False
            log.error("GUI: no se pudo guardar la carrera: %s", error)
            messagebox.showerror("Taxímetro", "No se pudo guardar la carrera en el historial.")
        if guardada:
            self.mensaje_var.set(f"Carrera finalizada. Total: {resumen['importe']:.2f} €")
        else:
            self.mensaje_var.set(f"Carrera finalizada (NO guardada). Total: {resumen['importe']:.2f} €")

    def _refrescar(self):
        # Actualización en tiempo real sin bloquear la UI
        if self.app.en_carrera:
            estado = self.app.estado.upper()
            self.estado_var.set(estado)
            self.lbl_estado.config(fg="#38761d" if estado == "MOVIMIENTO" else "#b45f06")
            self.importe_var.set(f"{self.app.importe_actual:.2f} €")
        else:
            self.estado_var.set("SIN CARRERA")
            self.lbl_estado.config(fg="#0b5394")
            self.importe_var.set("0.00 €")
        self.root.after(300, self._refrescar)


def pedir_password(root, texto):
    return simpledialog.askstring("Taxímetro", texto, show="*", parent=root)


def main():
    configurar_log()
    log.info("Arranque GUI del taxímetro")
    root = tk.Tk()
    root.withdraw()

    def input_gui(prompt):
        return pedir_password(root, prompt)

    def print_gui(msg):
        messagebox.showinfo("Taxímetro", msg)

    ok = autenticar(input_fn=input_gui, print_fn=print_gui)
    if not ok:
        log.warning("GUI: acceso denegado o cancelado")
        root.destroy()
        return

    root.deiconify()
    app = Taximetro(tarifas=cargar_tarifas())
    TaximetroGUI(root, app)
    root.mainloop()


if __name__ == "__main__":
    main()
