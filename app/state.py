"""
app/state.py — Estado global de la sesión.

Actúa como única fuente de verdad durante toda la ejecución.
El controller escribe aquí, las pantallas leen de aquí.
Ningún módulo de core o ui mantiene su propio estado persistente.
"""

from dataclasses import dataclass, field
from typing import Optional
from pathlib import Path
import pandas as pd


@dataclass
class LoadState:
    """Estado de la pantalla 1 — Carga de archivos."""
    path_cu:       Optional[Path] = None
    path_c5:       Optional[Path] = None
    path_catalog:  Optional[Path] = None
    df_cu_raw:     Optional[pd.DataFrame] = None
    df_c5_raw:     Optional[pd.DataFrame] = None
    loaded:        bool = False


@dataclass
class ValidationState:
    """Estado de la pantalla 2 — Validación y limpieza."""
    alerts_cu:     list = field(default_factory=list)   # lista de ValidationAlert
    alerts_c5:     list = field(default_factory=list)
    has_errors:    bool = False    # True si hay ❌ bloqueantes
    validated:     bool = False


@dataclass
class CleanState:
    """Estado de la pantalla 3 — Datos limpios."""
    df_cu_clean:   Optional[pd.DataFrame] = None
    df_c5_clean:   Optional[pd.DataFrame] = None
    tfidf_groups_cu: Optional[dict] = None   # mapeo nombre → canónico
    tfidf_groups_c5: Optional[dict] = None
    presence_grid_cu: Optional[pd.DataFrame] = None
    presence_grid_c5: Optional[pd.DataFrame] = None
    cleaned:       bool = False


@dataclass
class ModelConfig:
    """Configuración elegida en pantalla 4."""
    tfidf_umbral:           float = 0.92
    modelos_activos:        list  = field(default_factory=lambda: [
        "LinearRegression", "Ridge", "RandomForest",
        "GradientBoosting", "XGBoost"
    ])
    predecir_hasta:         str   = "2026-III"
    inicios_activos:        list  = field(default_factory=lambda: [1, 2])
    separar_empresarial:    bool  = True
    separar_sectorial:      bool  = True
    excluir_incompletas:    list  = field(default_factory=lambda: [
        ("2026-II", 4)    # 2026-II Inicio_2 por defecto
    ])
    min_lanzamientos:       int   = 3
    umbral_descontinuado:   int   = 4
    intervalo_confianza:    bool  = True


@dataclass
class TrainingState:
    """Estado de la pantalla 5 — Entrenamiento."""
    progress_cu:    float = 0.0    # 0.0 a 1.0
    progress_c5:    float = 0.0
    paso_actual_cu: str   = ""
    paso_actual_c5: str   = ""
    log_entries:    list  = field(default_factory=list)  # lista de strings
    running:        bool  = False
    finished:       bool  = False
    elapsed_sec:    float = 0.0


@dataclass
class ResultsState:
    """Estado de pantallas 6 y 7 — Métricas y predicciones."""
    df_results_cu:  Optional[pd.DataFrame] = None   # expanding window
    df_results_c5:  Optional[pd.DataFrame] = None
    cv_cu:          Optional[pd.DataFrame] = None   # TimeSeriesSplit CV
    cv_c5:          Optional[pd.DataFrame] = None
    mejor_cu:       str = ""
    mejor_c5:       str = ""
    pred_cu_26ii:   Optional[pd.DataFrame] = None   # 2026-II Inicio_2
    pred_c5_26ii:   Optional[pd.DataFrame] = None
    pred_cu_26iii_i1: Optional[pd.DataFrame] = None
    pred_cu_26iii_i2: Optional[pd.DataFrame] = None
    pred_c5_26iii_i1: Optional[pd.DataFrame] = None
    pred_c5_26iii_i2: Optional[pd.DataFrame] = None
    df_tr_cu:       Optional[pd.DataFrame] = None   # sustento histórico CU
    df_tr_c5:       Optional[pd.DataFrame] = None
    perdida_cu:     Optional[pd.DataFrame] = None   # cursos no lanzados
    computed:       bool = False


@dataclass
class ExportState:
    """Estado de la pantalla 8 — Exportación."""
    output_path:    Optional[Path] = None
    hojas_activas:  list = field(default_factory=lambda: [
        "Métricas CU (Cursos)",
        "Métricas C5 (Diplomas)",
        "Predicciones CU 2026-II",
        "Predicciones C5 2026-II",
        "Resumen Ejecutivo",
        "Sustento Histórico CU",
        "Sustento Histórico C5",
        "Pred CU 2026-III",
        "Pred C5 2026-III",
        "Grid de presencia",
        "Programas nuevos y descontinuados",
    ])
    exported:       bool = False
    export_path:    Optional[Path] = None


@dataclass
class AppState:
    """
    Estado global de la sesión completa.
    El controller accede a esta instancia única.
    """
    load:       LoadState       = field(default_factory=LoadState)
    validation: ValidationState = field(default_factory=ValidationState)
    clean:      CleanState      = field(default_factory=CleanState)
    config:     ModelConfig     = field(default_factory=ModelConfig)
    training:   TrainingState   = field(default_factory=TrainingState)
    results:    ResultsState    = field(default_factory=ResultsState)
    export:     ExportState     = field(default_factory=ExportState)
    current_screen: int         = 0    # pantalla activa (0-8)

    def reset(self):
        """Reinicia el estado para una nueva sesión."""
        self.__init__()
