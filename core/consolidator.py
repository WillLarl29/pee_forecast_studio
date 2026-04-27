"""
core/consolidator.py — Consolidado y filtro temporal.

Convierte el DataFrame de alumnos individuales en un DataFrame
de 1 fila por (programa, convocatoria, inicio), con:
- Matriculados (conteo de DNI)
- Precio_medio (mediana de precios)
- Etiqueta legible conv_inicio_label
"""

import logging
import pandas as pd

log = logging.getLogger(__name__)

# Convocatorias con data completa que entran al entrenamiento
CONVS_VALIDAS = [
    "2024-I", "2024-II", "2024-III", "2024-IV", "2024-V",
    "2025-I", "2025-II", "2025-III", "2025-IV", "2025-V",
    "2026-I", "2026-II",
]


def consolidar(df: pd.DataFrame, group_nat: bool = False) -> pd.DataFrame:
    """
    Agrupa el DataFrame de alumnos individuales en una fila por
    (programa, convocatoria, inicio).

    Args:
        df:         DataFrame limpio con columnas prog_std, Programa_canon,
                    Naturaleza, Convocatoria, conv_num, inicio_num, precio
        group_nat:  Si True, el groupby incluye Naturaleza como clave
                    (necesario para C5 que tiene Empresarial y Sectorial)

    Returns:
        DataFrame consolidado con Matriculados y Precio_medio por paso,
        filtrado a las convocatorias válidas.
    """
    # Filtrar solo convocatorias con data completa
    df_f = df[df["Convocatoria"].isin(CONVS_VALIDAS)].copy()

    gb_cols = ["prog_std", "Programa_canon", "Naturaleza",
               "Convocatoria", "conv_num", "inicio_num"]

    cons = (
        df_f.groupby(gb_cols)
        .agg(
            Matriculados=("DNI", "count"),
            Precio_medio=("precio", "median"),
        )
        .reset_index()
    )

    cons["tipo_inicio"] = cons["inicio_num"].apply(
        lambda x: 1 if x % 2 != 0 else 2
    )
    cons["conv_inicio_label"] = (
        cons["Convocatoria"] + " · I" + cons["inicio_num"].astype(str)
    )

    sort_cols = (
        ["Naturaleza", "prog_std", "conv_num", "inicio_num"]
        if group_nat
        else ["prog_std", "conv_num", "inicio_num"]
    )
    cons = cons.sort_values(sort_cols).reset_index(drop=True)

    log.info(
        f"Consolidado: {len(cons)} filas | "
        f"{cons['prog_std'].nunique()} programas únicos | "
        f"Convocatorias: {cons['Convocatoria'].nunique()}"
    )
    return cons
