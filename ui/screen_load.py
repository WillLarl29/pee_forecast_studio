"""
ui/screen_load.py — Pantalla 1: CARGA DE ARCHIVOS
"""
import tkinter as tk
from tkinter import ttk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

from ui.base_view import BaseView


class ScreenLoad(BaseView):
    """Pantalla 1 — CARGA DE ARCHIVOS."""

    SCREEN_INDEX = 1

    def _build(self):
        self.make_title(
            text     = "CARGA DE ARCHIVOS",
            subtitle = "Selecciona los archivos Excel (.xlsx) con la data histórica",
        )

        # Variables para las rutas
        self.path_cu = tk.StringVar()
        self.path_c5 = tk.StringVar()
        self.path_catalog = tk.StringVar()

        # Contenedor de formularios
        form = tb.Frame(self, padding=(40, 20))
        form.pack(fill="both", expand=True)

        # Sección: Cursos (CU)
        self._make_file_input(
            form, "Base Histórica CU (Cursos):", self.path_cu, "db_final_Cu_Ok.xlsx"
        ).pack(fill="x", pady=10)

        # Sección: Diplomas (C5)
        self._make_file_input(
            form, "Base Histórica C5 (Diplomas):", self.path_c5, "db_final_C5_Ok.xlsx"
        ).pack(fill="x", pady=10)

        # Sección: Catálogo (Opcional)
        self._make_file_input(
            form, "Catálogo Maestro (Opcional):", self.path_catalog, "catalog.xlsx", is_optional=True
        ).pack(fill="x", pady=10)

        # Área de resultados/stats
        self.stats_frame = tb.Frame(form, padding=10)
        self.stats_frame.pack(fill="both", expand=True, pady=20)

        # Botones de navegación
        self.make_nav_buttons(
            self,
            on_back=lambda: self.navigate_to(0),
            on_next=self._on_load_click,
            next_text="Cargar Datos →",
        )

    def _make_file_input(self, parent, label, var, default_name, is_optional=False) -> tb.Frame:
        frame = tb.Frame(parent)
        tb.Label(frame, text=label, font=("Arial", 10, "bold")).pack(anchor="w")
        
        row = tb.Frame(frame)
        row.pack(fill="x", pady=4)
        
        entry = tb.Entry(row, textvariable=var)
        entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        btn = tb.Button(
            row, text="Buscar...", 
            bootstyle="secondary",
            command=lambda: self._browse(var)
        )
        btn.pack(side="right")
        
        # Intentar autocompletar si existe en data/input
        from app.config import INPUT_DIR
        default_path = INPUT_DIR / default_name
        if default_path.is_file():
            var.set(str(default_path))
            
        return frame

    def _browse(self, var):
        from tkinter import filedialog
        from pathlib import Path
        initial = Path(var.get()).parent if var.get() else "."
        p = filedialog.askopenfilename(
            initialdir=initial,
            title="Seleccionar archivo Excel",
            filetypes=[("Excel files", "*.xlsx *.xls")]
        )
        if p:
            var.set(p)

    def _on_load_click(self):
        from pathlib import Path
        
        # Obtener y limpiar rutas
        raw_cu = self.path_cu.get().strip()
        raw_c5 = self.path_c5.get().strip()
        raw_cat = self.path_catalog.get().strip()
        
        if not raw_cu or not raw_c5:
            self.show_message("Error", "Los archivos de CU y C5 son obligatorios.", "error")
            return

        p_cu = Path(raw_cu)
        p_c5 = Path(raw_c5)
        p_cat = Path(raw_cat) if raw_cat else None

        # Validación estricta de archivos
        if not p_cu.is_file():
            self.show_message("Error", f"El archivo de CU no existe o es una carpeta:\n{p_cu}", "error")
            return
        if not p_c5.is_file():
            self.show_message("Error", f"El archivo de C5 no existe o es una carpeta:\n{p_c5}", "error")
            return
        if p_cat and not p_cat.is_file():
            self.show_message("Error", f"El archivo de catálogo no existe o es una carpeta:\n{p_cat}", "error")
            return

        try:
            # Llamar al controller para cargar
            stats = self.controller.load_files(p_cu, p_c5, p_cat)
            self._show_stats(stats)
            # Habilitar navegación al siguiente paso
            self.navigate_to(2)
        except Exception as e:
            self.show_message("Error de Carga", f"No se pudieron cargar los archivos:\n{e}", "error")

    def _show_stats(self, stats):
        """Limpia el stats_frame y muestra el resumen de carga."""
        for w in self.stats_frame.winfo_children():
            w.destroy()
        
        tb.Label(self.stats_frame, text="✅ Carga Exitosa", font=("Arial", 12, "bold"), foreground="green").pack(pady=5)
        
        res = tb.Frame(self.stats_frame)
        res.pack()

        # CU Stats
        cu = stats["cu"]
        tb.Label(res, text=f"• CU: {cu['filas']:,} registros | {cu['programas']} programas | {cu['convocatorias']} convocatorias").pack(anchor="w")
        # C5 Stats
        c5 = stats["c5"]
        tb.Label(res, text=f"• C5: {c5['filas']:,} registros | {c5['programas']} programas | {c5['convocatorias']} convocatorias").pack(anchor="w")
