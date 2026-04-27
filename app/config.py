"""
app/config.py — Parámetros configurables globales de la aplicación.
Centraliza rutas, umbrales y constantes para que ningún módulo
tenga valores hardcodeados.
"""

from pathlib import Path

# ── Información de la app ─────────────────────────────────────
APP_NAME    = "PEE Forecast Studio"
APP_VERSION = "1.0.0"

# ── Rutas base ────────────────────────────────────────────────
ROOT_DIR    = Path(__file__).parent.parent
DATA_DIR    = ROOT_DIR / "data"
INPUT_DIR   = DATA_DIR / "input"
OUTPUT_DIR  = DATA_DIR / "output"
CACHE_DIR   = DATA_DIR / "cache"
ASSETS_DIR  = ROOT_DIR / "assets"
LOGS_DIR    = ROOT_DIR / "logs"

# ── Archivos específicos ──────────────────────────────────────
LOG_PATH               = LOGS_DIR / "app.log"
CATALOG_PATH           = DATA_DIR / "catalog.xlsx"
EXCLUSIONS_PATH        = DATA_DIR / "exclusions.json"
SESSION_CACHE_PATH     = CACHE_DIR / "session_state.pkl"
TFIDF_CACHE_PATH       = CACHE_DIR / "tfidf_vectorizer.pkl"
PRESENCE_CACHE_PATH    = CACHE_DIR / "presence_grid.pkl"

# ── Columnas requeridas en los archivos de entrada ────────────
REQUIRED_COLUMNS = [
    "DNI",
    "Programa",
    "Convocatoria",
    "PEE Empresarial",
    "Precio lista",
    "Naturaleza",
    "Tipo",
]

# ── Orden de convocatorias ────────────────────────────────────
ORDEN_CONV = {
    "2023-V": 0,
    "2024-I": 1,  "2024-II": 2,  "2024-III": 3, "2024-IV": 4,  "2024-V": 5,
    "2025-I": 6,  "2025-II": 7,  "2025-III": 8, "2025-IV": 9,  "2025-V": 10,
    "2026-I": 11, "2026-II": 12, "2026-III": 13,
}

# ── Mapeo PEE Empresarial → número de inicio ─────────────────
MAPEO_PEE_ESP = {
    "2023-V": {"V_PEE": 9, "VI_PEE": 10},
}
MAPEO_SUFIJO = {
    "-I":   {"Inicio_1": 1, "Inicio_2": 2,  "inicio_1": 1, "inicio_2": 2},
    "-II":  {"Inicio_1": 3, "Inicio_2": 4,  "inicio_1": 3, "inicio_2": 4},
    "-III": {"Inicio_1": 5, "Inicio_2": 6,  "inicio_1": 5, "inicio_2": 6},
    "-IV":  {"Inicio_1": 7, "Inicio_2": 8,  "inicio_1": 7, "inicio_2": 8},
    "-V":   {"Inicio_1": 9, "Inicio_2": 10, "inicio_1": 9, "inicio_2": 10},
}

# ── Parámetros del modelo (defaults) ─────────────────────────
DEFAULT_TFIDF_UMBRAL        = 0.92   # similitud coseno mínima para agrupar
DEFAULT_MIN_LANZAMIENTOS    = 3      # mínimo de lanzamientos para usar ML
DEFAULT_UMBRAL_DESCONTINUADO = 4     # convocatorias sin aparecer → descontinuado
DEFAULT_ALERTA_MAPE         = 30.0   # % MAPE a partir del cual se muestra ⚠️

NOMBRES_MODELOS = [
    "LinearRegression",
    "Ridge",
    "RandomForest",
    "GradientBoosting",
    "XGBoost",
]

FEATS = [
    "conv_num",
    "inicio_num",
    "tipo_inicio",
    "n_lanzamientos",
    "prom_hist",
    "med_hist",
    "std_hist",
    "lag1",
    "lag2",
    "tendencia",
    "n_ausencias_consecutivas",
    "tasa_presencia",
    "conv_desde_debut",
    "conv_desde_ultima",
    "estado_anterior",
]

# ── Stopwords (excluye 'no' deliberadamente) ──────────────────
STOPWORDS = {
    "de", "en", "el", "la", "con", "para", "y", "los", "las", "del",
    "a", "e", "un", "una", "por", "al", "o", "su", "se", "es",
}

# ── Estratos de confiabilidad de predicciones ─────────────────
ESTRATO_1 = "Alta"       # activo + historial completo → modelo ML
ESTRATO_2 = "Media"      # activo + ausencias recientes → ML + alerta
ESTRATO_3 = "Baja"       # pocas apariciones → heurística
ESTRATO_4 = "Nueva"      # sin historial → heurística cold-start
ESTRATO_5 = "Inactivo"   # descontinuado → no se predice

# ── Colores del semáforo de MAPE ─────────────────────────────
SEMAFORO = {
    "verde":     (0,   15),   # MAPE ≤ 15%
    "amarillo":  (15,  30),   # 15% < MAPE ≤ 30%
    "rojo":      (30, 999),   # MAPE > 30%
}

# ── Validaciones de calidad ───────────────────────────────────
MAX_PCT_PRECIO_NULO     = 5.0    # % máximo de precios nulos aceptado
MAX_SALTO_MATRICULA_PCT = 300.0  # % máximo de variación entre convocatorias
MIN_GRUPOS_POST_TFIDF   = 0.70   # mínimo de grupos tras TF-IDF (vs total únicos)
MIN_SIZE_EXCEL_BYTES    = 50_000 # tamaño mínimo del Excel exportado

# ── UI — dimensiones y tema ───────────────────────────────────
WINDOW_WIDTH  = 1100
WINDOW_HEIGHT = 720
THEME         = "flatly"         # tema ttkbootstrap
