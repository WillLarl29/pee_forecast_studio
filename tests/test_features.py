"""tests/test_features.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
from core.features import build_features


def _cons():
    return pd.DataFrame({
        "prog_std":          ["p1", "p1", "p1"],
        "Programa_canon":    ["Prog 1", "Prog 1", "Prog 1"],
        "Naturaleza":        ["Empresarial"] * 3,
        "Convocatoria":      ["2024-I", "2024-II", "2025-I"],
        "conv_num":          [1, 2, 6],
        "inicio_num":        [1, 1, 1],
        "tipo_inicio":       [1, 1, 1],
        "Precio_medio":      [1780.0] * 3,
        "Matriculados":      [50, 40, 60],
        "conv_inicio_label": ["2024-I · I1", "2024-II · I1", "2025-I · I1"],
    })


def test_primera_fila_sin_historial():
    df = build_features(_cons())
    primera = df[df["Convocatoria"] == "2024-I"].iloc[0]
    assert primera["n_lanzamientos"] == 0
    assert np.isnan(primera["lag1"])


def test_segunda_fila_con_lag1():
    df = build_features(_cons())
    segunda = df[df["Convocatoria"] == "2024-II"].iloc[0]
    assert segunda["n_lanzamientos"] == 1
    assert segunda["lag1"] == 50    # matriculados de 2024-I


def test_tercera_fila_tiene_lag2():
    df = build_features(_cons())
    tercera = df[df["Convocatoria"] == "2025-I"].iloc[0]
    assert tercera["n_lanzamientos"] == 2
    assert tercera["lag1"] == 40    # matriculados de 2024-II
    assert tercera["lag2"] == 50    # matriculados de 2024-I


def test_tendencia_requiere_3_puntos():
    df = build_features(_cons())
    # Solo hay 2 puntos antes del tercero → tendencia = 0
    segunda = df[df["Convocatoria"] == "2024-II"].iloc[0]
    assert segunda["tendencia"] == 0.0


def test_data_fuente_lista():
    df = build_features(_cons())
    tercera = df[df["Convocatoria"] == "2025-I"].iloc[0]
    assert "2024-I" in tercera["data_fuente"]
    assert "2024-II" in tercera["data_fuente"]


def test_lag_salta_ausencia():
    """lag1 debe apuntar al último real, no al anterior en tabla."""
    cons = pd.DataFrame({
        "prog_std":          ["p1", "p1", "p1", "p1"],
        "Programa_canon":    ["Prog 1"] * 4,
        "Naturaleza":        ["Empresarial"] * 4,
        "Convocatoria":      ["2024-I", "2024-II", "2024-III", "2025-I"],
        "conv_num":          [1, 2, 3, 6],
        "inicio_num":        [1, 1, 1, 1],
        "tipo_inicio":       [1, 1, 1, 1],
        "Precio_medio":      [1780.0] * 4,
        "Matriculados":      [50, 40, 0, 60],    # 0 = no se dictó
        "conv_inicio_label": ["2024-I · I1", "2024-II · I1", "2024-III · I1", "2025-I · I1"],
    })
    df = build_features(cons)
    cuarto = df[df["Convocatoria"] == "2025-I"].iloc[0]
    # lag1 debe ser 40 (último real, no el 0 de 2024-III)
    assert cuarto["lag1"] == 40
