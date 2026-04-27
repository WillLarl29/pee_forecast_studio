"""
ui/base_view.py — Clase base para todas las pantallas.

Provee:
- Componentes comunes (títulos, botones, tablas, barras de progreso)
- Estilos consistentes usando ttkbootstrap (alias tb)
- Navegación entre pantallas via controller
"""

import tkinter as tk
from tkinter import ttk
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from typing import Callable, Optional


class BaseView(tb.Frame):
    """
    Clase base que hereda tb.Frame.
    Cada pantalla (screen_*.py) hereda de BaseView.
    """

    # Colores institucionales
    COLOR_BLUE   = "#2E75B6"
    COLOR_DARK   = "#333F4F"
    COLOR_GREEN  = "#70AD47"
    COLOR_RED    = "#C00000"
    COLOR_GRAY   = "#f2f2f2"
    COLOR_WHITE  = "#ffffff"

    def __init__(self, parent, controller, **kwargs):
        tb.Frame.__init__(self, parent, **kwargs)
        self.controller = controller
        self.state      = controller.state
        self._build()

    def _build(self):
        """
        Construye los widgets de la pantalla.
        Cada subclase sobreescribe este método.
        """
        raise NotImplementedError

    # ── Componentes comunes ───────────────────────────────────

    def make_title(self, text: str, subtitle: str = "") -> tb.Frame:
        """Bloque de título con fondo oscuro."""
        # Seccion azul/oscura superior usando bootstyle secondary
        frame = tb.Frame(self, bootstyle="secondary")
        frame.pack(fill="x", pady=(0, 16))

        # Texto principal
        tb.Label(
            frame, text=text,
            font=("Arial", 18, "bold"),
            bootstyle="inverse-secondary"
        ).pack(anchor="w", padx=24, pady=(14, 2) if subtitle else (14, 14))

        if subtitle:
            tb.Label(
                frame, text=subtitle,
                font=("Arial", 10),
                bootstyle="inverse-secondary"
            ).pack(anchor="w", padx=24, pady=(0, 14))

        return frame

    def make_section(self, parent, title: str, color: str = None) -> tb.Frame:
        """
        Bloque con título de sección. 
        Usamos tb.Frame + tb.Label porque tb.LabelFrame es inconsistente.
        """
        container = tb.Frame(parent, padding=10)
        
        lbl = tb.Label(
            container, text=title.upper(), 
            font=("Arial", 10, "bold"), 
            bootstyle="primary"
        )
        lbl.pack(anchor="w", pady=(0, 5))
        
        sep = tb.Separator(container, orient="horizontal", bootstyle="primary")
        sep.pack(fill="x", pady=(0, 10))
        
        return container

    def make_alert_row(
        self, parent,
        level: str, message: str,
        detail_cmd: Optional[Callable] = None,
        row: int = 0,
    ) -> None:
        """Fila informativa con icono de color."""
        icons = {
            "error":   "❌",
            "warning": "⚠️",
            "info":    "ℹ️",
            "success": "✅"
        }
        colors = {
            "error":   self.COLOR_RED,
            "warning": "#E69138", # Naranja
            "info":    self.COLOR_BLUE,
            "success": self.COLOR_GREEN
        }
        icon  = icons.get(level,  "ℹ️")
        color = colors.get(level, self.COLOR_GRAY)

        tb.Label(
            parent, text=f"{icon}  {message}",
            font=("Arial", 10),
            foreground=color,
            padding=4
        ).pack(anchor="w", fill="x")

        if detail_cmd:
            tb.Button(
                parent, text="Ver detalle →",
                bootstyle="link",
                command=detail_cmd,
            ).pack(anchor="e")

    def make_table(self, parent, columns: list, height: int = 10) -> ttk.Treeview:
        """Genera un Treeview estilizado (usando ttk estándar ya que tb lo envuelve)."""
        container = tb.Frame(parent)
        container.pack(fill="both", expand=True, pady=10)

        # Scrollbar
        scroll = tb.Scrollbar(container, orient="vertical")
        scroll.pack(side="right", fill="y")

        tree = ttk.Treeview(
            container,
            columns=columns,
            show="headings",
            height=height,
            yscrollcommand=scroll.set
        )
        tree.pack(side="left", fill="both", expand=True)
        scroll.config(command=tree.yview)

        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=100, anchor="center")

        return tree

    def make_progress_bar(
        self, parent: tb.Frame,
        label: str, variable: tk.Variable
    ) -> tb.Frame:
        """Barra de progreso con etiqueta y porcentaje."""
        frame = tb.Frame(parent)
        tb.Label(frame, text=label, font=("Arial", 10, "bold")).pack(anchor="w")
        bar = tb.Progressbar(
            frame, variable=variable,
            maximum=100, length=400,
            bootstyle="info",
        )
        bar.pack(fill="x", pady=(4, 0))
        pct_label = tb.Label(frame, text="0%", font=("Arial", 9))
        pct_label.pack(anchor="e")
        
        # Sincronizar label con variable
        variable.trace_add("write", lambda n, i, m: pct_label.configure(
            text=f"{variable.get():.0f}%"
        ))
        return frame

    def make_nav_buttons(
        self, parent,
        on_back: Optional[Callable] = None,
        on_next: Optional[Callable] = None,
        next_text: str = "Siguiente →",
        next_style: str = "primary",
    ) -> tb.Frame:
        """Contenedor con botones de Atrás y Siguiente."""
        frame = tb.Frame(parent, padding=(20, 20))
        frame.pack(fill="x", side="bottom", pady=16, padx=24)

        if on_back:
            tb.Button(
                frame, text="← Atrás",
                bootstyle="secondary",
                command=on_back,
            ).pack(side="left")

        if on_next:
            tb.Button(
                frame, text=next_text,
                bootstyle=next_style,
                command=on_next,
            ).pack(side="right")

        return frame

    # ── Navegación y Diálogos ─────────────────────────────────

    def navigate_to(self, index: int):
        """Dispara evento de navegación capturado por MainWindow."""
        self.controller.state.current_screen = index
        self.event_generate("<<NavigateTo>>", when="tail")

    def show_message(self, title: str, message: str, level: str = "info"):
        """Muestra cuadro de diálogo."""
        from tkinter import messagebox
        funcs = {
            "info":    messagebox.showinfo,
            "warning": messagebox.showwarning,
            "error":   messagebox.showerror,
        }
        func = funcs.get(level, messagebox.showinfo)
        func(title, message)
