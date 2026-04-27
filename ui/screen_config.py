"""
ui/screen_config.py — Pantalla 4: CONFIGURACIÓN
Hereda de BaseView. Configura hiperparámetros y selección de modelos.
"""
import tkinter as tk
from tkinter import ttk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

from ui.base_view import BaseView


class ScreenConfig(BaseView):
    """Pantalla 4 — CONFIGURACIÓN DEL MODELO."""

    SCREEN_INDEX = 4

    def _build(self):
        self.make_title(
            text     = "CONFIGURACIÓN",
            subtitle = "Ajusta los parámetros para el entrenamiento y predicción",
        )

        container = tb.Frame(self, padding=(40, 10))
        container.pack(fill="both", expand=True)

        # --- Columna Izquierda: Modelos ---
        left = tb.Frame(container)
        left.pack(side="left", fill="both", expand=True, padx=(0, 20))
        
        sec_models = self.make_section(left, "Algoritmos a Evaluar")
        sec_models.pack(fill="x", pady=10)
        
        # En AppState.ModelConfig, modelos_activos es una lista. 
        # Mostramos los disponibles y permitimos que el usuario los vea.
        for model_name in self.state.config.modelos_activos:
            tb.Label(sec_models, text=f"✅ {model_name}", font=("Arial", 9)).pack(anchor="w", pady=2)

        # --- Columna Derecha: Parámetros ---
        right = tb.Frame(container)
        right.pack(side="right", fill="both", expand=True)

        sec_params = self.make_section(right, "Parámetros Generales")
        sec_params.pack(fill="x", pady=10)

        # Mapeo a AppState: tfidf_umbral, min_lanzamientos
        self._make_slider(sec_params, "Sensibilidad TF-IDF (Frecuencia de nombres):", 0.1, 0.99, self.state.config.tfidf_umbral)
        self._make_spinbox(sec_params, "Mínimo lanzamientos históricos:", 1, 10, self.state.config.min_lanzamientos)

        # Botones de navegación
        self.make_nav_buttons(
            self,
            on_back=lambda: self.navigate_to(3),
            on_next=self._on_next,
            next_text="Entrenar Modelos →",
            next_style="success"
        )

    def _on_next(self):
        # Sincronizar UI -> State
        self.state.config.tfidf_umbral = self.tfidf_var.get()
        self.state.config.min_lanzamientos = self.min_lanz_var.get()
        
        # Limpiar datos con el nuevo umbral antes de ir a entrenamiento
        self.controller.clean_data()
        self.navigate_to(5)

    def _make_slider(self, parent, label, v_min, v_max, initial_val):
        tb.Label(parent, text=label, font=("Arial", 9)).pack(anchor="w", pady=(10, 0))
        self.tfidf_var = tk.DoubleVar(value=initial_val)
        
        row = tb.Frame(parent)
        row.pack(fill="x")
        
        s = tb.Scale(row, from_=v_min, to=v_max, variable=self.tfidf_var, orient="horizontal")
        s.pack(side="left", fill="x", expand=True, pady=5)
        
        lbl_val = tb.Label(row, text=f"{initial_val:.2f}", width=5)
        lbl_val.pack(side="right", padx=10)
        
        self.tfidf_var.trace_add("write", lambda n, i, m: lbl_val.configure(text=f"{self.tfidf_var.get():.2f}"))

    def _make_spinbox(self, parent, label, v_min, v_max, initial_val):
        tb.Label(parent, text=label, font=("Arial", 9)).pack(anchor="w", pady=(10, 0))
        self.min_lanz_var = tk.IntVar(value=initial_val)
        
        sb = tb.Spinbox(parent, from_=v_min, to=v_max, textvariable=self.min_lanz_var, bootstyle="primary")
        sb.pack(fill="x", pady=5)
