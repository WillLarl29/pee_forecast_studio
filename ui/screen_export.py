"""
ui/screen_export.py — Pantalla 8: EXPORTAR
Hereda de BaseView. Genera el reporte Excel final.
"""
import tkinter as tk
from tkinter import ttk
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from pathlib import Path
import os

from ui.base_view import BaseView


class ScreenExport(BaseView):
    """Pantalla 8 — EXPORTACIÓN."""

    SCREEN_INDEX = 8

    def _build(self):
        from app.config import APP_NAME, OUTPUT_DIR
        import datetime

        self.make_title(
            text     = "EXPORTAR RESULTADOS",
            subtitle = "Genera el reporte ejecutivo en formato Excel",
        )

        container = tb.Frame(self, padding=(40, 20))
        container.pack(fill="both", expand=True)

        # Destino
        sec_dest = self.make_section(container, "Destino del Archivo")
        sec_dest.pack(fill="x", pady=10)

        self.path_out = tk.StringVar()
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
        default_path = OUTPUT_DIR / f"Reporte_{APP_NAME}_{timestamp}.xlsx"
        self.path_out.set(str(default_path))

        row = tb.Frame(sec_dest)
        row.pack(fill="x", pady=5)
        
        tb.Entry(row, textvariable=self.path_out).pack(side="left", fill="x", expand=True, padx=(0, 10))
        tb.Button(row, text="Cambiar...", bootstyle="secondary", command=self._browse_save).pack(side="right")

        # Opciones de hojas
        sec_sheets = self.make_section(container, "Hojas a Incluir")
        sec_sheets.pack(fill="x", pady=10)

        # Usar las hojas definidas en state.export
        self.sheet_vars = []
        grid = tb.Frame(sec_sheets)
        grid.pack(fill="x")
        
        for i, hoja in enumerate(self.state.export.hojas_activas):
            var = tk.BooleanVar(value=True)
            tb.Checkbutton(grid, text=hoja, variable=var).grid(row=i//2, column=i%2, sticky="w", pady=2, padx=10)
            self.sheet_vars.append((hoja, var))

        # Botón Exportar
        self.btn_export = tb.Button(
            self, text="GENERAR EXCEL FINAL", 
            bootstyle="success", 
            padding=(20, 10),
            command=self._on_export
        )
        self.btn_export.pack(pady=40)

        # Botones de navegación
        self.make_nav_buttons(
            self,
            on_back=lambda: self.navigate_to(7),
            on_next=None 
        )

    def _browse_save(self):
        from tkinter import filedialog
        p = filedialog.asksaveasfilename(
            title="Guardar Reporte Excel",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile=Path(self.path_out.get()).name
        )
        if p:
            self.path_out.set(p)

    def _on_export(self):
        # Filtrar solo hojas seleccionadas
        seleccionadas = [name for name, var in self.sheet_vars if var.get()]
        if not seleccionadas:
            self.show_message("Exportar", "Selecciona al menos una hoja para exportar.", "warning")
            return

        try:
            path = Path(self.path_out.get())
            path.parent.mkdir(parents=True, exist_ok=True)
            
            # El controller recibe path y lista de nombres de hojas
            success = self.controller.export(path, seleccionadas)
            
            if success:
                self.show_message("Éxito", f"Reporte generado en:\n{path}", "info")
                os.startfile(path.parent)
            else:
                self.show_message("Error", "Ocurrió un problema al generar el archivo. Revisa los logs.", "error")
            
        except Exception as e:
            self.show_message("Error", f"No se pudo exportar el archivo:\n{e}", "error")
