"""
core/features.py — Feature engineering para el modelo predictivo.

Construye el vector de features por (programa, convocatoria, inicio)
sin data leakage: cada fila solo usa información anterior a sí misma.

Features generadas:
  Temporales:    conv_num, inicio_num, tipo_inicio
  Históricas:    n_lanzamientos, prom_hist, med_hist, std_hist
  Lags:          lag1, lag2  (saltando ausencias, apunta al último real)
  Tendencia:     tendencia   (pendiente de regresión lineal)
  Presencia:     n_ausencias_consecutivas, tasa_presencia,
                 conv_desde_debut, conv_desde_ultima, estado_anterior
"""

import logging
from typing import Optional

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)


def build_features(
    cons: pd.DataFrame,
    presence_stats: Optional[pd.DataFrame] = None,
    group_nat: bool = False,
) -> pd.DataFrame:
    """
    Construye el dataset de features para entrenamiento/predicción.

    Args:
        cons:           Consolidado de consolidator.py
        presence_stats: Stats de presencia de presence.py (opcional)
                        Si no se provee, las features de presencia quedan en 0
        group_nat:      Si True, agrupa por (Naturaleza, prog_std)

    Returns:
        DataFrame con una fila por (programa, convocatoria, inicio)
        más todas las features. Las filas con n_lanzamientos=0 tienen
        features en NaN/0 (se usan para predicción de debuts).
    """
    rows = []
    group_key = ["Naturaleza", "prog_std"] if group_nat else ["prog_std"]

    for keys, grp in cons.groupby(group_key):
        grp = grp.sort_values(["conv_num", "inicio_num"]).reset_index(drop=True)

        for i in range(len(grp)):
            hist = grp.iloc[:i]
            n    = len(hist)

            # ── Lags que saltan ausencias ──────────────────────
            # Solo usan filas donde Matriculados > 0 (fue dictado)
            hist_dictado = hist[hist["Matriculados"] > 0]
            lag1 = hist_dictado["Matriculados"].iloc[-1] if len(hist_dictado) >= 1 else np.nan
            lag2 = hist_dictado["Matriculados"].iloc[-2] if len(hist_dictado) >= 2 else np.nan

            # ── Tendencia lineal sobre historial real ──────────
            if len(hist_dictado) >= 3:
                x   = np.arange(len(hist_dictado))
                y   = hist_dictado["Matriculados"].values
                tend = float(np.polyfit(x, y, 1)[0])
            else:
                tend = 0.0

            nat  = keys[0] if group_nat else grp.iloc[i]["Naturaleza"]
            prog = keys[1] if group_nat else keys

            row = {
                "prog_std"         : prog,
                "Programa"         : grp.iloc[i]["Programa_canon"],
                "Naturaleza"       : nat,
                "Convocatoria"     : grp.iloc[i]["Convocatoria"],
                "conv_num"         : grp.iloc[i]["conv_num"],
                "inicio_num"       : grp.iloc[i]["inicio_num"],
                "tipo_inicio"      : grp.iloc[i]["tipo_inicio"],
                "Precio_medio"     : grp.iloc[i]["Precio_medio"],
                "conv_inicio_label": grp.iloc[i]["conv_inicio_label"],
                "Matriculados"     : grp.iloc[i]["Matriculados"],
                # Features históricas
                "n_lanzamientos"   : n,
                "prom_hist"        : hist["Matriculados"].mean()   if n > 0 else np.nan,
                "med_hist"         : hist["Matriculados"].median() if n > 0 else np.nan,
                "std_hist"         : hist["Matriculados"].std()    if n > 1 else 0.0,
                "lag1"             : lag1,
                "lag2"             : lag2,
                "tendencia"        : tend,
                # Features de presencia (default 0, se sobreescribe abajo)
                "n_ausencias_consecutivas": 0,
                "tasa_presencia"          : 0.0,
                "conv_desde_debut"        : 0,
                "conv_desde_ultima"       : 0,
                "estado_anterior"         : 0,
                # Trazabilidad
                "data_fuente": str(hist["conv_inicio_label"].tolist())
                               if n > 0 else "sin histórico",
            }
            rows.append(row)

    df_ml = pd.DataFrame(rows)

    # ── Enriquecer con features de presencia ──────────────────
    if presence_stats is not None:
        ps = presence_stats[[
            "prog_std", "Convocatoria", "inicio_num",
            "n_ausencias_consec", "tasa_presencia",
            "conv_desde_debut", "conv_desde_ultima",
            "estado_anterior_dictado",
        ]].rename(columns={
            "n_ausencias_consec"   : "n_ausencias_consecutivas",
            "estado_anterior_dictado": "estado_anterior",
        })

        df_ml = df_ml.merge(
            ps,
            on=["prog_std", "Convocatoria", "inicio_num"],
            how="left",
            suffixes=("", "_ps"),
        )
        # Sobrescribir con valores enriquecidos donde existan
        for col in ["n_ausencias_consecutivas", "tasa_presencia",
                    "conv_desde_debut", "conv_desde_ultima", "estado_anterior"]:
            col_ps = col + "_ps"
            if col_ps in df_ml.columns:
                df_ml[col] = df_ml[col_ps].fillna(df_ml[col])
                df_ml.drop(columns=[col_ps], inplace=True)

    log.info(
        f"Features construidas: {df_ml.shape} | "
        f"Programas: {df_ml['prog_std'].nunique()} | "
        f"Con historial (≥1): {(df_ml['n_lanzamientos'] >= 1).sum()}"
    )
    return df_ml
