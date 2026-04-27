"""
core/loader.py — Carga de archivos Excel de entrada.

Responsabilidades:
- Leer los archivos .xlsx de CU y C5
- Normalizar tipos básicos (precio, inicio_num, conv_num)
- NO hace limpieza de nombres (eso es cleaner.py)
- NO hace validaciones de calidad (eso es validator.py)
"""

import logging
import numpy as np
import pandas as pd
from pathlib import Path

from app.config import (
    ORDEN_CONV, MAPEO_PEE_ESP, MAPEO_SUFIJO, REQUIRED_COLUMNS
)

log = logging.getLogger(__name__)


# ── Helpers ───────────────────────────────────────────────────

def _clean_price(v) -> float:
    """Convierte el precio lista a float limpio."""
    if pd.isna(v):
        return np.nan
    try:
        return float(str(v).replace("S/", "").replace(",", "").replace(" ", ""))
    except (ValueError, TypeError):
        return np.nan


def _pee_to_num(conv: str, pee: str) -> float:
    """Mapea (Convocatoria, PEE Empresarial) → número de inicio global."""
    conv, pee = str(conv), str(pee)
    if conv in MAPEO_PEE_ESP and pee in MAPEO_PEE_ESP[conv]:
        return float(MAPEO_PEE_ESP[conv][pee])
    for suf, m in MAPEO_SUFIJO.items():
        if conv.endswith(suf) and pee in m:
            return float(m[pee])
    return np.nan


def _base_load(path: Path, tipo: str) -> pd.DataFrame:
    """
    Carga común para CU y C5:
    1. Lee el Excel
    2. Agrega precio, inicio_num, conv_num, tipo_inicio
    3. Descarta filas sin inicio_num válido
    """
    log.info(f"Leyendo {tipo}: {path}")
    if not path.is_file():
        raise FileNotFoundError(f"El path '{path}' no es un archivo válido o no existe.")
    df = pd.read_excel(path)

    # Precio limpio
    df["precio"] = df["Precio lista"].apply(_clean_price)

    # Número de inicio
    df["inicio_num"] = df.apply(
        lambda r: _pee_to_num(r["Convocatoria"], r["PEE Empresarial"]),
        axis=1,
    )
    df = df.dropna(subset=["inicio_num"]).copy()
    df["inicio_num"] = df["inicio_num"].astype(int)

    # Número secuencial de convocatoria
    df["conv_num"] = df["Convocatoria"].map(ORDEN_CONV)

    # Tipo de inicio (1=impar, 2=par)
    df["tipo_inicio"] = df["inicio_num"].apply(lambda x: 1 if x % 2 != 0 else 2)

    log.info(f"{tipo} cargado: {len(df):,} registros válidos")
    return df


# ── API pública ───────────────────────────────────────────────

def load_cu(path: Path) -> pd.DataFrame:
    """Carga el archivo de Cursos (CU)."""
    return _base_load(path, "CU")


def load_c5(path: Path) -> pd.DataFrame:
    """Carga el archivo de Diplomas (C5)."""
    return _base_load(path, "C5")
