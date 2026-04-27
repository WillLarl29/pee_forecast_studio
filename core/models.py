"""
core/models.py — Definición y entrenamiento de los 5 modelos.

Responsabilidades:
- Instanciar los 5 modelos con sus parámetros base
- Ejecutar validación cruzada TimeSeriesSplit
- Entrenar el mejor modelo sobre el dataset completo
- Serializar y cargar modelos entrenados
"""

import logging
from typing import Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import (
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import TimeSeriesSplit
from xgboost import XGBRegressor

from app.config import FEATS, NOMBRES_MODELOS

log = logging.getLogger(__name__)


# ── Instanciación ─────────────────────────────────────────────

def get_modelos() -> dict:
    """
    Retorna un dict con instancias frescas de los 5 modelos.
    Se llama en cada paso del expanding window para evitar
    que el estado de un paso contamine el siguiente.
    """
    return {
        "LinearRegression": LinearRegression(),
        "Ridge":            Ridge(alpha=1.0),
        "RandomForest":     RandomForestRegressor(
            n_estimators=300,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        ),
        "GradientBoosting": GradientBoostingRegressor(
            n_estimators=300,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.8,
            random_state=42,
        ),
        "XGBoost":          XGBRegressor(
            n_estimators=300,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.8,
            random_state=42,
            verbosity=0,
        ),
    }


# ── Validación cruzada global ─────────────────────────────────

def cross_validate_all(
    df_ml: pd.DataFrame,
    n_splits: int = 5,
    modelos_activos: Optional[list] = None,
) -> pd.DataFrame:
    """
    Ejecuta TimeSeriesSplit sobre el dataset completo de features
    para obtener métricas de referencia de cada modelo.

    Usa solo filas con n_lanzamientos >= 3 (suficiente historial).
    Retorna un DataFrame con MAE, MAPE, RMSE, R² por modelo,
    ordenado de menor a mayor MAPE.

    Args:
        df_ml:           Dataset de features de features.py
        n_splits:        Número de folds del TimeSeriesSplit
        modelos_activos: Lista de nombres de modelos a evaluar.
                         Si None, usa todos los de NOMBRES_MODELOS.
    """
    if modelos_activos is None:
        modelos_activos = NOMBRES_MODELOS

    df_tr = (
        df_ml[df_ml["n_lanzamientos"] >= 3]
        .copy()
        .fillna({"lag1": 0, "lag2": 0, "prom_hist": 0, "med_hist": 0})
    )
    X = df_tr[FEATS]
    y = df_tr["Matriculados"]

    tscv = TimeSeriesSplit(n_splits=n_splits)
    results = {}

    for nombre in modelos_activos:
        mod_instances = get_modelos()
        mod = mod_instances[nombre]
        maes, mapes, rmses, r2s = [], [], [], []

        for tr_idx, te_idx in tscv.split(X):
            mod.fit(X.iloc[tr_idx], y.iloc[tr_idx])
            yp = np.maximum(mod.predict(X.iloc[te_idx]), 0)
            maes.append(mean_absolute_error(y.iloc[te_idx], yp))
            mapes.append(mean_absolute_percentage_error(y.iloc[te_idx], yp) * 100)
            rmses.append(np.sqrt(mean_squared_error(y.iloc[te_idx], yp)))
            r2s.append(r2_score(y.iloc[te_idx], yp))

        results[nombre] = {
            "MAE":  round(np.mean(maes),  4),
            "MAPE": round(np.mean(mapes), 4),
            "RMSE": round(np.mean(rmses), 4),
            "R2":   round(np.mean(r2s),   4),
        }
        log.info(
            f"CV {nombre}: MAPE={results[nombre]['MAPE']:.2f}% | "
            f"MAE={results[nombre]['MAE']:.2f} | R²={results[nombre]['R2']:.3f}"
        )

    df_cv = pd.DataFrame(results).T.round(4)
    df_cv = df_cv.sort_values("MAPE")
    return df_cv


def get_mejor_modelo(df_cv: pd.DataFrame) -> str:
    """Retorna el nombre del modelo con menor MAPE en CV."""
    return df_cv["MAPE"].idxmin()


# ── Entrenamiento final ───────────────────────────────────────

def entrenar_mejor(
    df_ml: pd.DataFrame,
    mejor: str,
) -> tuple:
    """
    Entrena el mejor modelo sobre TODO el dataset disponible
    (todas las filas con n_lanzamientos >= 3).

    Retorna:
        (modelo_entrenado, df_train_con_predicciones)
        df_train incluye columnas Pred_hist y Error_pct
        para construir el sustento histórico.
    """
    df_tr = (
        df_ml[df_ml["n_lanzamientos"] >= 3]
        .copy()
        .fillna({"lag1": 0, "lag2": 0, "prom_hist": 0, "med_hist": 0})
    )
    X = df_tr[FEATS]
    y = df_tr["Matriculados"]

    mod_instances = get_modelos()
    mod = mod_instances[mejor]
    mod.fit(X, y)

    df_tr["Pred_hist"] = (
        np.maximum(mod.predict(X), 0).round(0).astype(int)
    )
    df_tr["Error_pct"] = (
        (df_tr["Matriculados"] - df_tr["Pred_hist"]).abs()
        / df_tr["Matriculados"].replace(0, np.nan)
        * 100
    )

    log.info(
        f"Modelo final entrenado: {mejor} | "
        f"Filas: {len(df_tr):,}"
    )
    return mod, df_tr


# ── Predicción individual ─────────────────────────────────────

def predecir_fila(
    mod,
    frow: dict,
    n_lanzamientos: int,
    prom_hist: float,
    mejor: str,
) -> tuple[int, str]:
    """
    Predice para una sola fila de features.

    Si n_lanzamientos >= 3 usa el modelo ML.
    Si n_lanzamientos < 3 usa el promedio histórico (heurística).

    Retorna:
        (prediccion_int, metodo_str)
    """
    if n_lanzamientos >= 3:
        X_pred = pd.DataFrame([frow])[FEATS]
        pv     = max(0.0, mod.predict(X_pred)[0])
        return int(round(pv)), mejor
    else:
        return int(round(prom_hist)) if not np.isnan(prom_hist) else 0, "Promedio histórico"


# ── Serialización ─────────────────────────────────────────────

def guardar_modelo(mod, path) -> bool:
    """Serializa el modelo entrenado a disco."""
    try:
        joblib.dump(mod, path)
        log.info(f"Modelo guardado: {path}")
        return True
    except Exception as e:
        log.warning(f"No se pudo guardar el modelo: {e}")
        return False


def cargar_modelo(path):
    """Carga un modelo serializado desde disco."""
    try:
        mod = joblib.load(path)
        log.info(f"Modelo cargado: {path}")
        return mod
    except Exception as e:
        log.warning(f"No se pudo cargar el modelo: {e}")
        return None
