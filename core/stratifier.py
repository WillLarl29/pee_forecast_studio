"""
core/stratifier.py — Estratificación de predicciones por confiabilidad.

Asigna a cada predicción un estrato que indica cuán confiable es,
basándose en el historial del programa y su estado en el grid de presencia.

Estratos:
  ESTRATO_1 "Alta"     → programa activo con historial completo → modelo ML
  ESTRATO_2 "Media"    → programa activo con ausencias recientes → ML + alerta
  ESTRATO_3 "Baja"     → pocas apariciones (< min_lanzamientos) → heurística
  ESTRATO_4 "Nueva"    → sin historial previo → cold-start
  ESTRATO_5 "Inactivo" → descontinuado → no se predice (solo informativo)
"""

import logging

import pandas as pd

from app.config import (
    DEFAULT_UMBRAL_DESCONTINUADO,
    ESTRATO_1, ESTRATO_2, ESTRATO_3, ESTRATO_4, ESTRATO_5,
    DEFAULT_MIN_LANZAMIENTOS,
)

log = logging.getLogger(__name__)


def estratificar_predicciones(
    df_pred: pd.DataFrame,
    grid: pd.DataFrame,
    min_lanzamientos: int = DEFAULT_MIN_LANZAMIENTOS,
    umbral_descontinuado: int = DEFAULT_UMBRAL_DESCONTINUADO,
) -> pd.DataFrame:
    """
    Añade la columna 'Estrato' a df_pred con la confiabilidad de cada fila.

    Lógica de asignación (en orden de precedencia):
    1. Si el programa está descontinuado en el grid → ESTRATO_5
    2. Si N_lanzamientos == 0                       → ESTRATO_4 (nuevo)
    3. Si N_lanzamientos < min_lanzamientos         → ESTRATO_3 (baja)
    4. Si tiene ausencias consecutivas recientes    → ESTRATO_2 (media)
    5. Resto                                        → ESTRATO_1 (alta)

    Modifica df_pred in-place y también lo retorna.
    """
    if df_pred.empty:
        return df_pred

    # Últimas ausencias consecutivas por programa desde el grid
    ultimas = (
        grid[grid["Convocatoria"] == grid["Convocatoria"].max()]
        [["prog_std", "n_ausencias_consec"]]
        .rename(columns={"n_ausencias_consec": "_ausencias_recientes"})
    )

    # Programas descontinuados
    desc = set(
        grid[grid["estado"] == "descontinuado"]["prog_std"].unique()
    )

    df_pred = df_pred.merge(ultimas, on="prog_std", how="left")
    df_pred["_ausencias_recientes"] = df_pred["_ausencias_recientes"].fillna(0)

    def _asignar(row) -> str:
        if row["prog_std"] in desc:
            return ESTRATO_5
        n = row.get("N_lanzamientos", 0)
        if n == 0:
            return ESTRATO_4
        if n < min_lanzamientos:
            return ESTRATO_3
        if row["_ausencias_recientes"] >= 2:
            return ESTRATO_2
        return ESTRATO_1

    df_pred["Estrato"] = df_pred.apply(_asignar, axis=1)
    df_pred.drop(columns=["_ausencias_recientes"], inplace=True, errors="ignore")

    conteo = df_pred["Estrato"].value_counts().to_dict()
    log.info(f"Estratificación: {conteo}")
    return df_pred


def resumen_estratos(df_pred: pd.DataFrame) -> dict:
    """
    Retorna el total de matriculados e ingresos agrupado por estrato.
    Útil para el panel de Pantalla 7.
    """
    if "Estrato" not in df_pred.columns:
        return {}

    return (
        df_pred.groupby("Estrato")
        .agg(
            N_programas      =("prog_std",         "count"),
            Matriculados_pred=("Matriculados_pred", "sum"),
            Ingreso_estimado =("Ingreso_estimado",  "sum"),
        )
        .to_dict("index")
    )
