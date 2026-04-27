"""
ui/screen_validate.py — Pantalla 2: VALIDACIÓN
Hereda de BaseView. Muestra alertas de calidad y permite correcciones.
"""
import tkinter as tk
from tkinter import ttk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

from ui.base_view import BaseView


class ScreenValidate(BaseView):
    """Pantalla 2 — VALIDACIÓN."""

    SCREEN_INDEX = 2

    def _build(self):
        self.make_title(
            text     = "VALIDACIÓN DE CALIDAD",
            subtitle = "Revisión de integridad de los datos cargados",
        )

        # Contenedor principal
        self.main_container = tb.Frame(self, padding=(40, 10))
        self.main_container.pack(fill="both", expand=True)

        # Botones de navegación
        self.make_nav_buttons(
            self,
            on_back=lambda: self.navigate_to(1),
            on_next=self._on_next,
            next_text="Continuar →",
        )

        self._render_content()

    def _on_next(self):
        if self.state.validation.has_errors:
            self.show_message("Validación", "Debes corregir los errores críticos antes de continuar.", "warning")
        else:
            try:
                # Procesar limpieza para generar grid de presencia antes de ir a vista previa
                self.controller.clean_data()
                self.navigate_to(3)
            except Exception as e:
                self.show_message("Error", f"Error al procesar datos:\n{e}", "error")

    def _render_content(self):
        """Renderiza las alertas según el estado actual."""
        for w in self.main_container.winfo_children():
            w.destroy()
        
        # Secciones de CU y C5
        self._render_alerts_section("Cursos (CU)", self.state.validation.alerts_cu)
        tb.Separator(self.main_container, orient="horizontal").pack(fill="x", pady=20)
        self._render_alerts_section("Diplomas (C5)", self.state.validation.alerts_c5)

        # Resumen y botón de corrección
        summary_frame = tb.Frame(self.main_container, padding=20)
        summary_frame.pack(fill="x")

        if self.state.validation.has_errors:
            tb.Label(
                summary_frame, 
                text="❌ Existen errores críticos que impiden continuar.",
                font=("Arial", 11, "bold"),
                foreground=self.COLOR_RED
            ).pack(side="left")
            
            tb.Button(
                summary_frame,
                text="APLICAR CORRECCIONES AUTOMÁTICAS",
                bootstyle="success",
                command=self._apply_fixes
            ).pack(side="right")
        else:
            tb.Label(
                summary_frame, 
                text="✅ Datos validados exitosamente.",
                font=("Arial", 11, "bold"),
                foreground=self.COLOR_GREEN
            ).pack(side="left")

    def _render_alerts_section(self, title, alerts):
        sec = self.make_section(self.main_container, title)
        sec.pack(fill="x", pady=5)

        if not alerts:
            tb.Label(sec, text="No se encontraron observaciones.", font=("Arial", 9), foreground="gray").pack(anchor="w")
            return

        for i, alert in enumerate(alerts):
            self.make_alert_row(
                sec, 
                level   = alert["level"], 
                message = alert["message"],
                detail_cmd = lambda a=alert: self.show_message("Detalle", a["detail"])
            )

    def _apply_fixes(self):
        try:
            self.controller.apply_auto_fixes()
            self._render_content()
            self.show_message("Éxito", "Correcciones aplicadas correctamente.", "info")
        except Exception as e:
            self.show_message("Error", f"No se pudieron aplicar las correcciones:\n{e}", "error")
