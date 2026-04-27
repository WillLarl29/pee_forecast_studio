"""
ui/main_window.py — Ventana principal de la aplicación.

Orquesta la navegación entre las 9 pantallas.
El controller la instancia y llama a mainloop().
"""

from pathlib import Path
import tkinter as tk
from tkinter import ttk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

from app.config import (
    APP_NAME, APP_VERSION,
    WINDOW_WIDTH, WINDOW_HEIGHT, THEME,
    ASSETS_DIR,
)
from ui.screen_welcome     import ScreenWelcome
from ui.screen_load        import ScreenLoad
from ui.screen_validate    import ScreenValidate
from ui.screen_preview     import ScreenPreview
from ui.screen_config      import ScreenConfig
from ui.screen_training    import ScreenTraining
from ui.screen_metrics     import ScreenMetrics
from ui.screen_predictions import ScreenPredictions
from ui.screen_export      import ScreenExport


SCREENS = [
    ScreenWelcome,
    ScreenLoad,
    ScreenValidate,
    ScreenPreview,
    ScreenConfig,
    ScreenTraining,
    ScreenMetrics,
    ScreenPredictions,
    ScreenExport,
]


class MainWindow(tb.Window):
    """Ventana principal con navegación entre pantallas."""

    def __init__(self, controller):
        super().__init__(
            title    = f"{APP_NAME} — v{APP_VERSION}",
            themename= THEME,
            size     = (WINDOW_WIDTH, WINDOW_HEIGHT),
            resizable= (True, True),
        )
        self.controller = controller

        # Icono
        icon_path = ASSETS_DIR / "icon.ico"
        if icon_path.exists():
            try:
                self.iconbitmap(str(icon_path))
            except Exception:
                pass

        # Centrar ventana
        self._center()

        # Construir layout
        self._build_header()
        self._build_stepper()
        self._build_content()

        # Mostrar pantalla inicial
        self._show_screen(0)

        # Escuchar eventos de navegación emitidos por las pantallas
        self.bind_all("<<NavigateTo>>", self._on_navigate)

    def _center(self):
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x  = (sw - WINDOW_WIDTH)  // 2
        y  = (sh - WINDOW_HEIGHT) // 2
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}+{x}+{y}")

    def _build_header(self):
        """Barra superior con logo y nombre de la app."""
        header = tb.Frame(self, bootstyle="dark", padding=(16, 10))
        header.pack(fill="x")

        tb.Label(
            header,
            text=f"  {APP_NAME}",
            font=("Arial", 14, "bold"),
            bootstyle="inverse-dark",
        ).pack(side="left")

        tb.Label(
            header,
            text=f"v{APP_VERSION}",
            font=("Arial", 9),
            bootstyle="inverse-dark",
        ).pack(side="right", padx=8)

    def _build_stepper(self):
        """Barra de pasos (stepper) con los 9 pasos numerados."""
        self._stepper_frame = tb.Frame(self, padding=(16, 8))
        self._stepper_frame.pack(fill="x")
        self._step_labels = []

        step_names = [
            "Bienvenida", "Cargar", "Validar", "Vista previa",
            "Configurar", "Entrenar", "Métricas", "Predicciones", "Exportar",
        ]
        for i, name in enumerate(step_names):
            lbl = tb.Label(
                self._stepper_frame,
                text=f" {i} {name} ",
                font=("Arial", 8),
                padding=(4, 2),
            )
            lbl.pack(side="left", padx=1)
            self._step_labels.append(lbl)

        tb.Separator(self, orient="horizontal").pack(fill="x")

    def _update_stepper(self, current: int):
        """Resalta el paso activo en el stepper."""
        for i, lbl in enumerate(self._step_labels):
            if i == current:
                lbl.configure(bootstyle="primary-inverse")
            elif i < current:
                lbl.configure(bootstyle="success-inverse")
            else:
                lbl.configure(bootstyle="secondary")

    def _build_content(self):
        """Contenedor principal donde se montan las pantallas."""
        self._content = tb.Frame(self)
        self._content.pack(fill="both", expand=True)
        self._current_screen_widget = None

    def _show_screen(self, index: int):
        """Destruye la pantalla actual y monta la nueva."""
        if self._current_screen_widget is not None:
            self._current_screen_widget.destroy()

        screen_cls = SCREENS[index]
        screen     = screen_cls(self._content, self.controller)
        screen.pack(fill="both", expand=True)
        self._current_screen_widget = screen

        self.controller.state.current_screen = index
        self._update_stepper(index)

    def _on_navigate(self, event):
        """Responde al evento <<NavigateTo>> emitido por las pantallas."""
        target = self.controller.state.current_screen
        if 0 <= target < len(SCREENS):
            self._show_screen(target)
