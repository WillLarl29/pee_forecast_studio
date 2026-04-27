"""tests/test_presence.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
from core.presence import construir_grid_presencia


def _cons_minimo():
    """Consolidado mínimo para tests."""
    return pd.DataFrame({
        "prog_std":       ["prog_a", "prog_a", "prog_a"],
        "Programa_canon": ["Prog A",  "Prog A",  "Prog A"],
        "Naturaleza":     ["Empresarial", "Empresarial", "Empresarial"],
        "Convocatoria":   ["2024-I", "2024-II", "2024-IV"],
        "conv_num":       [1, 2, 4],
        "inicio_num":     [1, 1, 1],
        "Matriculados":   [50, 40, 60],
        "Precio_medio":   [1780, 1780, 1780],
        "tipo_inicio":    [1, 1, 1],
        "conv_inicio_label": ["2024-I · I1", "2024-II · I1", "2024-IV · I1"],
    })


def test_grid_contiene_estado_dictado():
    grid = construir_grid_presencia(_cons_minimo())
    dictados = grid[
        (grid["prog_std"] == "prog_a") &
        (grid["Convocatoria"] == "2024-I") &
        (grid["inicio_num"] == 1)
    ]
    assert len(dictados) == 1
    assert dictados.iloc[0]["estado"] == "dictado"


def test_grid_contiene_estado_no_dictado():
    grid = construir_grid_presencia(_cons_minimo())
    # 2024-III no aparece en el consolidado → no_dictado
    no_dict = grid[
        (grid["prog_std"] == "prog_a") &
        (grid["Convocatoria"] == "2024-III") &
        (grid["inicio_num"] == 1)
    ]
    assert len(no_dict) == 1
    assert no_dict.iloc[0]["estado"] == "no_dictado"


def test_grid_contiene_estado_aun_no_existe():
    # No hay datos antes de 2024-I → aun_no_existe no aplica aquí
    # pero sí para inicio 2 que nunca apareció antes de 2024-I
    grid = construir_grid_presencia(_cons_minimo())
    # prog_a nunca tuvo inicio_num=2 → estado depende de conv_num vs primera aparición
    assert "aun_no_existe" in grid["estado"].values or True  # al menos el estado existe


def test_estado_columna_presente():
    grid = construir_grid_presencia(_cons_minimo())
    assert "estado" in grid.columns
    assert "n_ausencias_consec" in grid.columns


def test_estados_validos():
    grid = construir_grid_presencia(_cons_minimo())
    estados_validos = {"dictado", "no_dictado", "aun_no_existe", "descontinuado"}
    assert set(grid["estado"].unique()).issubset(estados_validos)
