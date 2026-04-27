"""
core/presence.py — Grid de presencia y clasificación del estado de programas.

Construye la tabla completa de todas las combinaciones
(programa × convocatoria × inicio) y clasifica cada celda como:

  'dictado'        → el programa se dictó en esa convocatoria/inicio
  'no_dictado'     → existía pero no se programó ese ciclo
  'aun_no_existe'  → antes de su primera aparición
  'descontinuado'  → N convocatorias consecutivas sin aparecer (N configurable)

Esta información alimenta:
  - Features del modelo (n_ausencias_consecutivas, tasa_presencia, etc.)
  - Estratificación de predicciones
  - Hoja "Grid de presencia" del Excel final
"""

import logging
from typing import Optional

import pandas as pd
import numpy as np

from app.config import DEFAULT_UMBRAL_DESCONTINUADO, ORDEN_CONV

log = logging.getLogger(__name__)

# Convocatorias de análisis (las mismas que el entrenamiento)
CONVS_ANALISIS = [
    "2024-I", "2024-II", "2024-III", "2024-IV", "2024-V",
    "2025-I", "2025-II", "2025-III", "2025-IV", "2025-V",
    "2026-I", "2026-II", "2026-III",
]
INICIOS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]


def construir_grid_presencia(
    cons: pd.DataFrame,
    umbral_descontinuado: int = DEFAULT_UMBRAL_DESCONTINUADO,
) -> pd.DataFrame:
    """
    Construye el grid completo (programa × convocatoria × inicio)
    y clasifica el estado de cada celda.

    Args:
        cons:                  Consolidado de consolidator.py
        umbral_descontinuado:  Nro de convocatorias consecutivas sin aparecer
                               para clasificar como 'descontinuado'

    Returns:
        DataFrame con columnas:
        prog_std | Programa_canon | Naturaleza | Convocatoria | conv_num |
        inicio_num | Matriculados | estado | n_ausencias_consec
    """
    # ── Grid completo ──────────────────────────────────────────
    progs = cons[["prog_std", "Programa_canon", "Naturaleza"]].drop_duplicates()

    grid_rows = []
    for _, prog_row in progs.iterrows():
        for conv in CONVS_ANALISIS:
            for inicio in INICIOS:
                grid_rows.append({
                    "prog_std":      prog_row["prog_std"],
                    "Programa_canon":prog_row["Programa_canon"],
                    "Naturaleza":    prog_row["Naturaleza"],
                    "Convocatoria":  conv,
                    "conv_num":      ORDEN_CONV.get(conv, 99),
                    "inicio_num":    inicio,
                })

    grid = pd.DataFrame(grid_rows)

    # ── Merge con datos reales ────────────────────────────────
    # Merge con datos reales — prog_std viene del grid base (izquierda)
    grid = grid.merge(
        cons[["prog_std", "Convocatoria", "inicio_num", "Matriculados"]],
        on=["prog_std", "Convocatoria", "inicio_num"],
        how="left",
        suffixes=("", "_cons"),
    )

    # ── Calcular primera y última aparición por programa ──────
    apariciones = cons.groupby("prog_std").agg(
        primera_conv_num=("conv_num", "min"),
        ultima_conv_num=("conv_num", "max"),
    ).reset_index()

    grid = grid.merge(apariciones, on="prog_std", how="left")

    # ── Clasificar estado ─────────────────────────────────────
    def clasificar(row) -> str:
        if not pd.isna(row["Matriculados"]):
            return "dictado"
        if row["conv_num"] < row["primera_conv_num"]:
            return "aun_no_existe"
        # Calcular ausencias consecutivas desde la última aparición
        ausencias = row["conv_num"] - row["ultima_conv_num"]
        if ausencias >= umbral_descontinuado:
            return "descontinuado"
        return "no_dictado"

    grid["estado"] = grid.apply(clasificar, axis=1)

    # ── Calcular n_ausencias_consecutivas ─────────────────────
    # Para cada (prog, inicio), contar cuántas convocatorias seguidas
    # no se dictó hasta la celda actual
    grid = grid.sort_values(["prog_std", "inicio_num", "conv_num"])

    # Calcular ausencias consecutivas sin perder columnas en pandas 2.x
    # Se usa una solución vectorizada para evitar el problema de groupby+apply
    grid = grid.sort_values(["prog_std", "inicio_num", "conv_num"]).reset_index(drop=True)
    grid["n_ausencias_consec"] = 0
    consec_arr = []
    prev_key  = None
    consec    = 0
    for _, row in grid.iterrows():
        key = (row["prog_std"], row["inicio_num"])
        if key != prev_key:
            consec   = 0
            prev_key = key
        if row["estado"] == "dictado":
            consec = 0
        elif row["estado"] == "no_dictado":
            consec += 1
        consec_arr.append(consec)
    grid["n_ausencias_consec"] = consec_arr

        # Limpiar columnas auxiliares
    grid = grid.drop(columns=["primera_conv_num", "ultima_conv_num"],
                     errors="ignore")

    n_dictado       = (grid["estado"] == "dictado").sum()
    n_no_dictado    = (grid["estado"] == "no_dictado").sum()
    n_descontinuado = (grid["estado"] == "descontinuado").sum()
    log.info(
        f"Grid de presencia: {len(grid):,} celdas | "
        f"dictado={n_dictado:,} | no_dictado={n_no_dictado:,} | "
        f"descontinuado={n_descontinuado:,}"
    )
    return grid


def calcular_stats_presencia(grid: pd.DataFrame) -> pd.DataFrame:
    """
    Calcula estadísticas de presencia por programa para usar como features:
    - tasa_presencia: % de convocatorias en que sí se dictó
    - conv_desde_debut: convocatorias desde el primer lanzamiento
    - conv_desde_ultima: convocatorias desde la última aparición
    - estado_anterior: si la convocatoria anterior fue dictada (bool)

    Retorna DataFrame indexado por (prog_std, Convocatoria, inicio_num).
    """
    dictado = grid[grid["estado"] == "dictado"]

    # Tasa de presencia
    tasa = (
        grid[grid["estado"].isin(["dictado", "no_dictado"])]
        .groupby("prog_std")
        .apply(lambda g: (g["estado"] == "dictado").mean())
        .rename("tasa_presencia")
        .reset_index()
    )

    # Primera y última aparición
    aparic = dictado.groupby("prog_std").agg(
        primer_conv_num=("conv_num", "min"),
        ultimo_conv_num=("conv_num", "max"),
    ).reset_index()

    stats = grid[["prog_std", "Convocatoria", "inicio_num", "conv_num", "estado", "n_ausencias_consec"]].copy()
    stats = stats.merge(tasa,   on="prog_std", how="left")
    stats = stats.merge(aparic, on="prog_std", how="left")

    stats["conv_desde_debut"]  = stats["conv_num"] - stats["primer_conv_num"]
    stats["conv_desde_ultima"] = stats["conv_num"] - stats["ultimo_conv_num"]
    stats["conv_desde_debut"]  = stats["conv_desde_debut"].clip(lower=0)
    stats["conv_desde_ultima"] = stats["conv_desde_ultima"].clip(lower=0)

    # Estado anterior
    stats = stats.sort_values(["prog_std", "inicio_num", "conv_num"])
    stats["estado_anterior"] = (
        stats.groupby(["prog_std", "inicio_num"])["estado"]
        .shift(1)
        .fillna("aun_no_existe")
    )
    stats["estado_anterior_dictado"] = (
        stats["estado_anterior"] == "dictado"
    ).astype(int)

    return stats
