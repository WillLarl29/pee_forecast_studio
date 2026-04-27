"""
ui/screen_preview.py — Pantalla 3: VISTA PREVIA
Hereda de BaseView. Muestra el estado actual de los grupos y su presencia.
"""
import tkinter as tk
from tkinter import ttk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

from ui.base_view import BaseView


class ScreenPreview(BaseView):
    """Pantalla 3 — VISTA PREVIA."""

    SCREEN_INDEX = 3

    def _build(self):
        self.make_title(
            text     = "VISTA PREVIA DE DATOS",
            subtitle = "Grupos detectados y frecuencia de aparición por convocatoria",
        )

        # Notebook para separar CU y C5
        self.notebook = tb.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=20, pady=10)

        self.tab_cu = tb.Frame(self.notebook)
        self.tab_c5 = tb.Frame(self.notebook)
        
        self.notebook.add(self.tab_cu, text="  Cursos (CU)  ")
        self.notebook.add(self.tab_c5, text="  Diplomas (C5)  ")

        # Renderizar tablas
        self._render_table(self.tab_cu, self.state.clean.presence_grid_cu)
        self._render_table(self.tab_c5, self.state.clean.presence_grid_c5)

        # Botones de navegación
        self.make_nav_buttons(
            self,
            on_back=lambda: self.navigate_to(2),
            on_next=lambda: self.navigate_to(4)
        )

    def _render_table(self, parent, df):
        if df is None or df.empty:
            tb.Label(parent, text="No hay datos para mostrar.", padding=40).pack()
            return

        columns = list(df.columns)
        tree = self.make_table(parent, columns, height=15)
        
        # Insertar datos (primeras 100 filas por performance)
        for _, row in df.head(100).iterrows():
            tree.insert("", "end", values=list(row))
