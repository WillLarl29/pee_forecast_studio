"""
core/validator.py — Validaciones de datos (capas 1 y 6).

Genera objetos ValidationAlert que la UI consume para mostrar
el semáforo de estado en Pantalla 2.
"""

import logging
from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd

from app.config import (
    REQUIRED_COLUMNS, MAX_PCT_PRECIO_NULO,
    MAX_SALTO_MATRICULA_PCT, MIN_GRUPOS_POST_TFIDF,
    MIN_SIZE_EXCEL_BYTES, ORDEN_CONV,
)

log = logging.getLogger(__name__)

Level = Literal["ok", "warning", "error"]


@dataclass
class ValidationAlert:
    """Resultado de una validación individual."""
    code:    str      # identificador único de la regla
    level:   Level    # 'ok' | 'warning' | 'error'
    message: str      # mensaje para mostrar en UI
    detail:  str = "" # filas o valores afectados (para [Ver detalle])
    count:   int = 0  # cantidad de registros afectados
    pct:     float = 0.0  # porcentaje sobre el total


# ── Validaciones de entrada (Capa 1) ──────────────────────────

def validate_dataframe(df: pd.DataFrame, tipo: str) -> list[ValidationAlert]:
    """
    Ejecuta todas las validaciones de capa 1 sobre un DataFrame.
    Retorna lista de ValidationAlert ordenada por severidad.
    """
    alerts = []
    n = len(df)

    # 1. Estructura: columnas requeridas
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        alerts.append(ValidationAlert(
            code="MISSING_COLUMNS", level="error",
            message=f"Columnas faltantes: {missing}",
            detail=str(missing),
        ))
    else:
        alerts.append(ValidationAlert(
            code="MISSING_COLUMNS", level="ok",
            message="Estructura de columnas correcta",
        ))

    # 2. DNI presente y sin nulos masivos
    if "DNI" in df.columns:
        n_dni_null = df["DNI"].isna().sum()
        pct_null   = n_dni_null / n * 100 if n > 0 else 0
        if pct_null > 10:
            alerts.append(ValidationAlert(
                code="DNI_NULLS", level="error",
                message=f"DNI con {pct_null:.1f}% nulos — revisar archivo",
                count=n_dni_null, pct=pct_null,
            ))
        else:
            alerts.append(ValidationAlert(
                code="DNI_NULLS", level="ok",
                message="Columna DNI presente y sin nulos masivos",
            ))

    # 3. Convocatorias reconocibles
    if "Convocatoria" in df.columns:
        no_reconoc = df[~df["Convocatoria"].isin(ORDEN_CONV.keys())]
        if len(no_reconoc) > 0:
            vals = no_reconoc["Convocatoria"].unique().tolist()
            alerts.append(ValidationAlert(
                code="UNKNOWN_CONV", level="warning",
                message=f"{len(no_reconoc)} registros con convocatorias no reconocidas",
                detail=str(vals[:10]),
                count=len(no_reconoc),
                pct=len(no_reconoc) / n * 100,
            ))
        else:
            alerts.append(ValidationAlert(
                code="UNKNOWN_CONV", level="ok",
                message="Convocatorias dentro del rango esperado",
            ))

    # 4. Precio nulo
    if "Precio lista" in df.columns:
        n_precio_null = df["Precio lista"].isna().sum()
        pct_precio    = n_precio_null / n * 100 if n > 0 else 0
        level         = "warning" if pct_precio <= MAX_PCT_PRECIO_NULO else "error"
        if n_precio_null > 0:
            alerts.append(ValidationAlert(
                code="PRECIO_NULO", level=level,
                message=f"{n_precio_null} registros con precio nulo ({pct_precio:.2f}%)",
                count=n_precio_null, pct=pct_precio,
            ))
        else:
            alerts.append(ValidationAlert(
                code="PRECIO_NULO", level="ok",
                message="Sin registros con precio nulo",
            ))

    # 5. Duplicados exactos
    if "DNI" in df.columns and "Programa" in df.columns:
        dup_cols = ["DNI", "Programa", "Convocatoria"]
        dup_cols = [c for c in dup_cols if c in df.columns]
        dups = df[df.duplicated(subset=dup_cols, keep=False)]
        if len(dups) > 0:
            alerts.append(ValidationAlert(
                code="DUPLICADOS", level="error",
                message=f"{len(dups)} registros duplicados exactos",
                detail=dups[dup_cols].head(10).to_string(),
                count=len(dups),
                pct=len(dups) / n * 100,
            ))
        else:
            alerts.append(ValidationAlert(
                code="DUPLICADOS", level="ok",
                message="Sin duplicados exactos",
            ))

    # 6. Nombres con variantes (detección simple por longitud de grupos)
    if "Programa" in df.columns:
        # Contar programas con variantes de capitalización
        prog_lower = df["Programa"].str.lower().str.strip()
        n_orig     = df["Programa"].nunique()
        n_lower    = prog_lower.nunique()
        n_variantes = n_orig - n_lower
        if n_variantes > 0:
            alerts.append(ValidationAlert(
                code="VARIANTES_NOMBRES", level="warning",
                message=f"{n_variantes} nombres con variantes detectadas "
                        f"(mayúsculas, tildes, espacios)",
                count=n_variantes,
            ))

    log.info(f"{tipo} validado — {len(alerts)} alertas")
    return sorted(alerts, key=lambda a: {"error": 0, "warning": 1, "ok": 2}[a.level])


# ── Correcciones automáticas ──────────────────────────────────

def apply_auto_fixes(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aplica correcciones automáticas no destructivas:
    - Elimina duplicados exactos (mantiene el primero)
    - Elimina espacios en columna Programa
    """
    df = df.copy()
    n_before = len(df)

    # Eliminar duplicados exactos
    dup_cols = [c for c in ["DNI", "Programa", "Convocatoria"] if c in df.columns]
    if dup_cols:
        df = df.drop_duplicates(subset=dup_cols, keep="first")

    # Limpiar espacios en Programa
    if "Programa" in df.columns:
        df["Programa"] = df["Programa"].str.strip()

    n_after = len(df)
    log.info(f"Auto-fixes: {n_before - n_after} registros eliminados")
    return df


# ── Validaciones post-predicción (Capa 6) ────────────────────

def validate_predictions(df_pred: pd.DataFrame,
                          df_hist: pd.DataFrame) -> list[ValidationAlert]:
    """
    Valida las predicciones generadas antes de exportarlas.
    df_pred: resultado del predictor (columna 'Matriculados_pred')
    df_hist: consolidado histórico (columna 'Matriculados')
    """
    alerts = []

    # 1. Sin negativos
    n_neg = (df_pred["Matriculados_pred"] < 0).sum()
    if n_neg > 0:
        alerts.append(ValidationAlert(
            code="PRED_NEGATIVA", level="error",
            message=f"{n_neg} predicciones negativas detectadas",
            count=n_neg,
        ))

    # 2. Ningún programa activo con predicción 0
    activos_cero = df_pred[
        (df_pred["Confianza"].isin(["Alta", "Media"])) &
        (df_pred["Matriculados_pred"] == 0)
    ]
    if len(activos_cero) > 0:
        alerts.append(ValidationAlert(
            code="PRED_CERO_ACTIVO", level="warning",
            message=f"{len(activos_cero)} programas activos con predicción 0",
            count=len(activos_cero),
        ))

    # 3. Ninguna predicción > 2× el máximo histórico del programa
    max_hist = df_hist.groupby("prog_std")["Matriculados"].max()
    df_pred_merged = df_pred.merge(
        max_hist.rename("max_hist"), on="prog_std", how="left"
    )
    excesivas = df_pred_merged[
        df_pred_merged["Matriculados_pred"] > df_pred_merged["max_hist"] * 2
    ]
    if len(excesivas) > 0:
        alerts.append(ValidationAlert(
            code="PRED_EXCESIVA", level="warning",
            message=f"{len(excesivas)} predicciones superan 2× el máximo histórico",
            count=len(excesivas),
        ))

    if not alerts:
        alerts.append(ValidationAlert(
            code="PRED_OK", level="ok",
            message="Todas las predicciones pasaron las validaciones",
        ))

    return alerts
