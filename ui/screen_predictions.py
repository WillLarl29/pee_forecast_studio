"""
ui/screen_predictions.py — Pantalla 7: PREDICCIONES
Hereda de BaseView. Muestra el resultado final (matricula proyectada).
"""
import tkinter as tk
from tkinter import ttk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

from ui.base_view import BaseView


class ScreenPredictions(BaseView):
    """Pantalla 7 — PREDICCIONES FINALES."""

    SCREEN_INDEX = 7

    def _build(self):
        self.make_title(
            text     = "PREDICCIONES",
            subtitle = "Resultados individuales por programa para las próximas convocatorias",
        )

        container = tb.Frame(self, padding=(40, 10))
        container.pack(fill="both", expand=True)

        # Tabs para diferentes inicios
        self.notebook = tb.Notebook(container)
        self.notebook.pack(fill="both", expand=True)

        self.tab_26ii = tb.Frame(self.notebook, padding=10)
        self.tab_26iii = tb.Frame(self.notebook, padding=10)
        
        self.notebook.add(self.tab_26ii, text="  2026-II  ")
        self.notebook.add(self.tab_26iii, text="  2026-III  ")

        # Mapeo AppState: results.pred_cu_26ii, etc.
        self._render_pred(self.tab_26ii, self.state.results.pred_cu_26ii)
        self._render_pred(self.tab_26iii, self.state.results.pred_cu_26iii_i1)

        # Botones de navegación
        self.make_nav_buttons(
            self,
            on_back=lambda: self.navigate_to(6),
            on_next=lambda: self.navigate_to(8),
            next_text="Exportar Reporte →"
        )

    def _render_pred(self, parent, df):
        if df is None or df.empty:
            tb.Label(parent, text="No hay predicciones generadas.").pack(pady=20)
            return

        columns = list(df.columns)
        tree = self.make_table(parent, columns, height=15)
        
        for _, row in df.iterrows():
            vals = []
            for v in row:
                if isinstance(v, (int, float)):
                    vals.append(f"{v:,.2f}" if v % 1 != 0 else f"{int(v):,}")
                else:
                    vals.append(str(v))
            tree.insert("", "end", values=vals)
