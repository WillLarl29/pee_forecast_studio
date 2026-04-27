"""
ui/screen_training.py — Pantalla 5: ENTRENAMIENTO
Hereda de BaseView. Ejecuta el pipeline del predictor y muestra progreso.
"""
import tkinter as tk
from tkinter import ttk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

from ui.base_view import BaseView


class ScreenTraining(BaseView):
    """Pantalla 5 — ENTRENAMIENTO."""

    SCREEN_INDEX = 5

    def _build(self):
        self.make_title(
            text     = "ENTRENAMIENTO",
            subtitle = "Evaluando múltiples algoritmos via Expanding Window Cross-Validation",
        )

        # Botones de navegación (Primero, para que se empaqueten abajo)
        self.nav_frame = self.make_nav_buttons(
            self,
            on_back=lambda: self.navigate_to(4),
            on_next=lambda: self.navigate_to(6),
            next_text="Ver Métricas →"
        )
        self._set_nav_state("disabled")

        # Botón para iniciar (Abajo del contenedor)
        self.btn_train = tb.Button(
            self, text="INICIAR ENTRENAMIENTO", 
            bootstyle="success", 
            command=self._start_training,
            padding=(20, 10)
        )
        self.btn_train.pack(side="bottom", pady=10)

        # Contenedor para progreso y logs (Toma el resto del espacio)
        container = tb.Frame(self, padding=20)
        container.pack(fill="both", expand=True)

        # Variables de progreso
        self.prog_cu = tk.DoubleVar(value=0)
        self.prog_c5 = tk.DoubleVar(value=0)
        self.lbl_cu = tk.StringVar(value="Esperando...")
        self.lbl_c5 = tk.StringVar(value="Esperando...")

        # Barras de progreso
        self.make_progress_bar(container, "Progreso Cursos (CU):", self.prog_cu).pack(fill="x", pady=5)
        tb.Label(container, textvariable=self.lbl_cu, font=("Arial", 8), bootstyle="secondary").pack(anchor="w", padx=5)

        self.make_progress_bar(container, "Progreso Diplomas (C5):", self.prog_c5).pack(fill="x", pady=(10, 5))
        tb.Label(container, textvariable=self.lbl_c5, font=("Arial", 8), bootstyle="secondary").pack(anchor="w", padx=5)

        # Consola de log
        tb.Label(container, text="Registro de Actividad:", font=("Arial", 10, "bold")).pack(anchor="w", pady=(10, 5))
        self.log_txt = tk.Text(container, height=6, font=("Consolas", 9), bg="#f8f9fa", state="disabled")
        self.log_txt.pack(fill="both", expand=True)

    def _set_nav_state(self, state):
        for child in self.nav_frame.winfo_children():
            if isinstance(child, tb.Button):
                child.configure(state=state)

    def _start_training(self):
        self.btn_train.configure(state="disabled")
        self._set_nav_state("disabled")
        self._log("Iniciando pipeline de entrenamiento...")
        
        # El controller ya gestiona el hilo
        try:
            self.controller.train(
                on_progress=self._on_progress_callback,
                on_done=lambda: self.after(0, self._on_finish)
            )
        except Exception as e:
            self._log(f"Error al iniciar entrenamiento: {e}")
            self.btn_train.configure(state="normal")

    def _on_progress_callback(self, tipo, paso, total, mensaje, **kwargs):
        pct = (paso / total) * 100
        msg = f"Paso {paso}/{total}: {mensaje}"

        def update():
            if tipo == "CU":
                self.prog_cu.set(pct)
                self.lbl_cu.set(msg)
            else:
                self.prog_c5.set(pct)
                self.lbl_c5.set(msg)
            self._log(f"[{tipo}] {msg}")

        self.after(0, update)

    def _on_finish(self):
        self.btn_train.configure(state="normal")
        if self.state.training.finished:
            self._log("✅ ENTRENAMIENTO COMPLETADO EXITOSAMENTE")
            self.show_message("Éxito", "El entrenamiento ha finalizado.", "info")
            self._set_nav_state("normal")
        else:
            self._log("❌ EL ENTRENAMIENTO SE DETUVO O FALLÓ")
            self.show_message("Atención", "El proceso no terminó correctamente. Revisa los logs.", "warning")

    def _log(self, text):
        from datetime import datetime
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_txt.configure(state="normal")
        self.log_txt.insert("end", f"[{ts}] {text}\n")
        self.log_txt.see("end")
        self.log_txt.configure(state="disabled")
