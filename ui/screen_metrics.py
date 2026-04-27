"""
ui/screen_metrics.py — Pantalla 6: MÉTRICAS
Hereda de BaseView. Muestra la tabla de comparación de modelos (MAPE).
"""
import tkinter as tk
from tkinter import ttk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

from ui.base_view import BaseView


class ScreenMetrics(BaseView):
    """Pantalla 6 — MÉTRICAS DE DESEMPEÑO."""

    SCREEN_INDEX = 6

    def _build(self):
        self.make_title(
            text     = "MÉTRICAS DE CALIDAD",
            subtitle = "Precisión de los modelos tras la validación cruzada",
        )

        container = tb.Frame(self, padding=(40, 10))
        container.pack(fill="both", expand=True)

        # Tabs CU/C5
        self.notebook = tb.Notebook(container)
        self.notebook.pack(fill="both", expand=True)

        self.tab_cu = tb.Frame(self.notebook, padding=10)
        self.tab_c5 = tb.Frame(self.notebook, padding=10)
        
        self.notebook.add(self.tab_cu, text="  Métricas CU  ")
        self.notebook.add(self.tab_c5, text="  Métricas C5  ")

        # Mapeo AppState: results.cv_cu, results.mejor_cu
        self._render_metrics(self.tab_cu, self.state.results.cv_cu, self.state.results.mejor_cu)
        self._render_metrics(self.tab_c5, self.state.results.cv_c5, self.state.results.mejor_c5)

        # Botones de navegación
        self.make_nav_buttons(
            self,
            on_back=lambda: self.navigate_to(5),
            on_next=lambda: self.navigate_to(7),
            next_text="Ver Predicciones →"
        )

    def _render_metrics(self, parent, df_cv, mejor_nombre):
        if df_cv is None or df_cv.empty: 
            tb.Label(parent, text="No hay métricas disponibles (hacer entrenamiento primero)").pack(pady=20)
            return
        
        # Header resumen
        header = tb.Frame(parent)
        header.pack(fill="x", pady=(0, 10))
        
        tb.Label(header, text="Mejor Modelo (Min MAPE): ", font=("Arial", 11)).pack(side="left")
        tb.Label(header, text=mejor_nombre, font=("Arial", 11, "bold"), foreground=self.COLOR_BLUE).pack(side="left")

        # Tabla de métricas
        # Nota: Ajustamos columnas según lo que retorne el predictor (normalmente Modelo, MAPE, etc.)
        cols = list(df_cv.columns)
        tree = self.make_table(parent, cols, height=10)

        for _, r in df_cv.iterrows():
            vals = []
            for col in cols:
                v = r[col]
                if isinstance(v, float):
                    vals.append(f"{v:.2f}%" if "MAPE" in col.upper() else f"{v:.4f}")
                else:
                    vals.append(str(v))
            tree.insert("", "end", values=vals)
        
        # Mensaje interpretativo
        msg = "El MAPE (Mean Absolute Percentage Error) indica el error promedio en porcentaje."
        tb.Label(parent, text=msg, font=("Arial", 9), foreground="gray").pack(pady=10)
