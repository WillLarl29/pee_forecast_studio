"""tests/test_stratifier.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
from core.stratifier import estratificar_predicciones
from app.config import ESTRATO_1, ESTRATO_3, ESTRATO_4, ESTRATO_5


def _pred_df():
    return pd.DataFrame({
        "prog_std":          ["prog_activo", "prog_pocos", "prog_nuevo"],
        "Matriculados_pred": [42, 10, 5],
        "Ingreso_estimado":  [74760, 17800, 8900],
        "N_lanzamientos":    [8, 2, 0],
        "Confianza":         ["Alta", "Baja", "Baja"],
        "Naturaleza":        ["Empresarial", "Empresarial", "Empresarial"],
    })


def _grid_df():
    rows = []
    for prog in ["prog_activo", "prog_pocos", "prog_nuevo"]:
        for conv in ["2024-I", "2024-II", "2026-II"]:
            rows.append({
                "prog_std":          prog,
                "Convocatoria":      conv,
                "inicio_num":        1,
                "estado":            "dictado" if prog == "prog_activo" else "no_dictado",
                "n_ausencias_consec": 0,
            })
    return pd.DataFrame(rows)


def test_estratifica_sin_error():
    df_pred = _pred_df()
    grid    = _grid_df()
    result  = estratificar_predicciones(df_pred, grid)
    assert "Estrato" in result.columns
    assert len(result) == 3


def test_programa_nuevo_es_estrato4():
    df_pred = _pred_df()
    grid    = _grid_df()
    result  = estratificar_predicciones(df_pred, grid)
    nuevo   = result[result["prog_std"] == "prog_nuevo"]
    assert nuevo.iloc[0]["Estrato"] == ESTRATO_4


def test_programa_pocos_es_estrato3():
    df_pred = _pred_df()
    grid    = _grid_df()
    result  = estratificar_predicciones(df_pred, grid)
    pocos   = result[result["prog_std"] == "prog_pocos"]
    assert pocos.iloc[0]["Estrato"] == ESTRATO_3


def test_programa_activo_es_estrato1():
    df_pred = _pred_df()
    grid    = _grid_df()
    result  = estratificar_predicciones(df_pred, grid)
    activo  = result[result["prog_std"] == "prog_activo"]
    assert activo.iloc[0]["Estrato"] == ESTRATO_1
