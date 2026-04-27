"""
ui/screen_welcome.py — Pantalla 0: BIENVENIDA
"""
import tkinter as tk
from tkinter import ttk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

from ui.base_view import BaseView


class ScreenWelcome(BaseView):
    """Pantalla 0 — BIENVENIDA."""

    SCREEN_INDEX = 0

    def _build(self):
        # Título
        self.make_title(
            text     = "BIENVENIDA",
            subtitle = "PEE Forecast Studio — Motor de Predicción",
        )

        # Contenedor central
        container = tb.Frame(self, padding=40)
        container.pack(fill="both", expand=True)

        # Logo / Texto grande
        tb.Label(
            container, 
            text="Motor de Predicción y Optimización de Catálogo",
            font=("Arial", 14, "bold"),
            bootstyle="primary"
        ).pack(pady=20)

        # Descripción
        desc = (
            "Esta herramienta permite proyectar la matriculación de cursos y diplomas "
            "en base al historial del PEE. Siga los pasos indicados en la barra superior "
            "para completar el flujo:\n\n"
            "1. Carga de archivos Excel (CU y C5)\n"
            "2. Validación y limpieza de datos\n"
            "3. Vista previa de grupos y presencia\n"
            "4. Configuración de parámetros de modelo\n"
            "5. Entrenamiento y validación\n"
            "6. Análisis de resultados y exportación final"
        )
        tb.Label(
            container, text=desc, font=("Arial", 10), wraplength=700, justify="left"
        ).pack(pady=10)

        # Botón para comenzar
        tb.Button(
            container, 
            text="Comenzar →", 
            bootstyle="primary", 
            padding=(20, 10),
            command=lambda: self.navigate_to(1)
        ).pack(pady=40)

        # Footer
        from app.config import APP_VERSION
        tb.Label(
            self, text=f"Versión {APP_VERSION}", font=("Arial", 8), foreground="gray"
        ).pack(side="bottom", pady=10)
