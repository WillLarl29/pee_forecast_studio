"""
core/metrics.py — Cálculo de métricas del modelo.

Funciones puras que reciben DataFrames y retornan métricas.
No tienen estado ni efectos secundarios.
"""

import logging

import numpy as np
import pandas as pd
from sklearn.metrics import (
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    r2_score,
)

log = logging.getLogger(__name__)


def safe_mape(real, pred) -> float:
    """MAPE seguro contra divisiones por cero y NaN."""
    if real is None or pred is None:
        return np.nan
    try:
        r, p = float(real), float(pred)
        if np.isnan(r) or np.isnan(p) or r == 0:
            return np.nan
        return abs(r - p) / r * 100
    except (TypeError, ValueError):
        return np.nan


def mape_por_convocatoria(
    df_res: pd.DataFrame,
    group_nat: bool = False,
) -> pd.DataFrame:
    """
    Calcula métricas por convocatoria sobre el resultado del expanding window.
    Solo usa filas con Tiene Data Real = True.

    Args:
        df_res:    DataFrame resultado del loop (df_results_cu o df_results_c5)
        group_nat: Si True, agrupa también por Naturaleza

    Returns:
        DataFrame con MAE, MAPE_pct, RMSE, R², N por convocatoria.
    """
    dr = df_res[df_res["Tiene Data Real"]].copy()
    dr = dr.dropna(subset=["Alumnos Reales", "Alumnos Predichos"])

    gb = ["Naturaleza", "Convocatoria"] if group_nat else ["Convocatoria"]

    def _metricas(g):
        real = g["Alumnos Reales"]
        pred = g["Alumnos Predichos"]
        n    = len(g)
        return pd.Series({
            "Real_total" : int(real.sum()),
            "Pred_total" : int(pred.sum()),
            "MAE"        : round(mean_absolute_error(real, pred), 2),
            "MAPE_pct"   : round(mean_absolute_percentage_error(real, pred) * 100, 2),
            "RMSE"       : round(np.sqrt(mean_squared_error(real, pred)), 2),
            "R2"         : round(r2_score(real, pred), 4) if n > 1 else np.nan,
            "N"          : n,
        })

    return dr.groupby(gb).apply(_metricas).reset_index()


def mape_por_year(df_res: pd.DataFrame) -> pd.DataFrame:
    """
    Calcula MAPE promedio por año.
    Agrupa por Naturaleza + Año.
    """
    dr = df_res[df_res["Tiene Data Real"]].copy()
    dr = dr.dropna(subset=["Alumnos Reales", "Alumnos Predichos"])
    dr["Año"] = dr["Convocatoria"].str[:4]

    def _yr(g):
        real = g["Alumnos Reales"]
        pred = g["Alumnos Predichos"]
        common = g[["Alumnos Reales", "Alumnos Predichos"]].dropna()
        mape = (
            mean_absolute_percentage_error(
                common["Alumnos Reales"], common["Alumnos Predichos"]
            ) * 100
            if len(common) > 0
            else np.nan
        )
        mae = (
            mean_absolute_error(common["Alumnos Reales"], common["Alumnos Predichos"])
            if len(common) > 0
            else np.nan
        )
        return pd.Series({
            "MAPE %"        : round(mape, 2),
            "MAE"           : round(mae, 2),
            "Total Real"    : int(real.sum()),
            "Total Predicho": int(pred.sum()),
        })

    return dr.groupby(["Naturaleza", "Año"]).apply(_yr).reset_index()


def resumen_global(df_res: pd.DataFrame) -> dict:
    """
    Retorna un dict con métricas globales del expanding window.
    Usado para el panel de Pantalla 6.
    """
    dr = df_res[df_res["Tiene Data Real"]].copy()
    dr = dr.dropna(subset=["Alumnos Reales", "Alumnos Predichos", "% MAPE Ensemble"])

    mapes = dr["% MAPE Ensemble"].dropna()

    return {
        "mape_promedio"   : round(mapes.mean(),   2) if len(mapes) > 0 else np.nan,
        "mape_mediana"    : round(mapes.median(), 2) if len(mapes) > 0 else np.nan,
        "pasos_evaluados" : len(dr),
        "pasos_totales"   : len(df_res),
        "pasos_sin_pred"  : int((df_res["Alumnos Predichos"].isna()).sum()),
        "pasos_solo_pred" : int((~df_res["Tiene Data Real"]).sum()),
    }
