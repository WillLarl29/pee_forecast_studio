"""
app/controller.py — Orquestador principal.

Conecta la UI con el Core sin que ninguno conozca al otro directamente.
La UI llama métodos del controller. El controller llama al core y
actualiza el state. La UI lee el state para renderizar.
"""

import logging
import threading
import joblib
from pathlib import Path
from typing import Callable, Optional

from app.state import AppState
from app.config import SESSION_CACHE_PATH

log = logging.getLogger(__name__)


class AppController:
    """
    Instancia única que vive durante toda la sesión.
    La ventana principal recibe una referencia a este controller.
    """

    def __init__(self):
        self.state = AppState()
        self._on_progress: Optional[Callable] = None   # callback hacia la UI
        log.info("AppController inicializado")

    # ── Ciclo de vida ─────────────────────────────────────────

    def run(self):
        """Arranca la ventana principal."""
        from ui.main_window import MainWindow
        self.window = MainWindow(controller=self)
        self.window.mainloop()

    # ── Pantalla 1: Carga ─────────────────────────────────────

    def load_files(self, path_cu: Path, path_c5: Path,
                   path_catalog: Optional[Path] = None) -> dict:
        """
        Carga los archivos Excel de entrada.
        Retorna un dict con stats rápidas para mostrar en la UI.
        """
        from core.loader import load_cu, load_c5

        log.info(f"Cargando CU: {path_cu}")
        log.info(f"Cargando C5: {path_c5}")

        df_cu = load_cu(path_cu)
        df_c5 = load_c5(path_c5)

        self.state.load.path_cu      = path_cu
        self.state.load.path_c5      = path_c5
        self.state.load.path_catalog = path_catalog
        self.state.load.df_cu_raw    = df_cu
        self.state.load.df_c5_raw    = df_c5
        self.state.load.loaded       = True

        stats = {
            "cu": {
                "filas":         len(df_cu),
                "convocatorias": df_cu["Convocatoria"].nunique(),
                "programas":     df_cu["Programa"].nunique(),
                "rango":         f"{df_cu['Convocatoria'].iloc[0]} → {df_cu['Convocatoria'].iloc[-1]}",
            },
            "c5": {
                "filas":         len(df_c5),
                "convocatorias": df_c5["Convocatoria"].nunique(),
                "programas":     df_c5["Programa"].nunique(),
                "rango":         f"{df_c5['Convocatoria'].iloc[0]} → {df_c5['Convocatoria'].iloc[-1]}",
            },
        }
        log.info(f"Carga exitosa — CU: {stats['cu']['filas']:,} filas | C5: {stats['c5']['filas']:,} filas")
        return stats

    # ── Pantalla 2: Validación ────────────────────────────────

    def validate(self) -> bool:
        """
        Ejecuta todas las validaciones de capa 1 y 2.
        Retorna True si puede continuar (sin errores bloqueantes).
        """
        from core.validator import validate_dataframe

        alerts_cu = validate_dataframe(self.state.load.df_cu_raw, tipo="CU")
        alerts_c5 = validate_dataframe(self.state.load.df_c5_raw, tipo="C5")

        self.state.validation.alerts_cu  = alerts_cu
        self.state.validation.alerts_c5  = alerts_c5
        self.state.validation.has_errors = any(a.level == "error"
                                                for a in alerts_cu + alerts_c5)
        self.state.validation.validated  = True

        log.info(f"Validación — CU: {len(alerts_cu)} alertas | "
                 f"C5: {len(alerts_c5)} alertas | "
                 f"Bloqueante: {self.state.validation.has_errors}")
        return not self.state.validation.has_errors

    def apply_fixes(self):
        """Aplica correcciones automáticas (eliminar duplicados, etc.)."""
        from core.validator import apply_auto_fixes

        self.state.load.df_cu_raw = apply_auto_fixes(self.state.load.df_cu_raw)
        self.state.load.df_c5_raw = apply_auto_fixes(self.state.load.df_c5_raw)
        log.info("Correcciones automáticas aplicadas")

    # ── Pantalla 3: Limpieza y vista previa ───────────────────

    def clean_data(self):
        """
        Ejecuta el pipeline completo de limpieza:
        mecánica → capitalización → programa_limpio → TF-IDF.
        """
        from core.cleaner import limpiar_df_programas
        from core.consolidator import consolidar
        from core.presence import construir_grid_presencia

        umbral = self.state.config.tfidf_umbral

        log.info(f"Limpiando datos con umbral TF-IDF={umbral}")
        df_cu_c = limpiar_df_programas(self.state.load.df_cu_raw, umbral_coseno=umbral)
        df_c5_c = limpiar_df_programas(self.state.load.df_c5_raw, umbral_coseno=umbral)

        self.state.clean.df_cu_clean = df_cu_c
        self.state.clean.df_c5_clean = df_c5_c

        # Grid de presencia
        cons_cu = consolidar(df_cu_c, group_nat=False)
        cons_c5 = consolidar(df_c5_c, group_nat=True)
        self.state.clean.presence_grid_cu = construir_grid_presencia(cons_cu)
        self.state.clean.presence_grid_c5 = construir_grid_presencia(cons_c5)
        self.state.clean.cleaned = True

        log.info("Limpieza completada")

    # ── Pantalla 5: Entrenamiento ─────────────────────────────

    def train(self, on_progress: Callable, on_done: Callable):
        """
        Lanza el entrenamiento en un hilo separado para no bloquear la UI.
        on_progress(tipo, step, total, mensaje) → callback hacia la barra de progreso.
        on_done() → callback cuando termina.
        """
        self.state.training.running  = True
        self.state.training.finished = False

        def _run():
            try:
                from core.predictor import run_pipeline
                run_pipeline(
                    state      = self.state,
                    on_progress= on_progress,
                )
                self.state.training.finished = True
                log.info("Entrenamiento completado")
            except Exception as e:
                log.exception(f"Error en entrenamiento: {e}")
            finally:
                self.state.training.running = False
                on_done()

        t = threading.Thread(target=_run, daemon=True)
        t.start()

    # ── Pantalla 8: Exportación ───────────────────────────────

    def export(self, output_path: Path, hojas: list) -> bool:
        """
        Exporta el Excel final con las hojas seleccionadas.
        Retorna True si el export fue exitoso.
        """
        from core.exporter import exportar_excel

        log.info(f"Exportando Excel → {output_path}")
        try:
            exportar_excel(
                state       = self.state,
                output_path = output_path,
                hojas       = hojas,
            )
            self.state.export.exported   = True
            self.state.export.export_path = output_path
            log.info("Export exitoso")
            return True
        except Exception as e:
            log.exception(f"Error en export: {e}")
            return False

    # ── Sesión ────────────────────────────────────────────────

    def save_session(self):
        """Serializa el estado actual a disco para poder reanudarlo."""
        try:
            SESSION_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
            joblib.dump(self.state, SESSION_CACHE_PATH)
            log.info("Sesión guardada")
        except Exception as e:
            log.warning(f"No se pudo guardar la sesión: {e}")

    def load_session(self) -> bool:
        """Carga una sesión anterior si existe. Retorna True si tuvo éxito."""
        if not SESSION_CACHE_PATH.exists():
            return False
        try:
            self.state = joblib.load(SESSION_CACHE_PATH)
            log.info("Sesión anterior cargada")
            return True
        except Exception as e:
            log.warning(f"No se pudo cargar la sesión: {e}")
            return False

    def new_session(self):
        """Reinicia el estado para empezar desde cero."""
        self.state.reset()
        log.info("Nueva sesión iniciada")
