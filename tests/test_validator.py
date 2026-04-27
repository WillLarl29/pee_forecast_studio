"""tests/test_validator.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import numpy as np
from core.validator import validate_dataframe, apply_auto_fixes


def _df_base():
    return pd.DataFrame({
        "DNI":            ["001", "002", "003"],
        "Programa":       ["Gestión Financiera", "BI Avanzado", "Logística"],
        "Convocatoria":   ["2024-I", "2024-I", "2025-I"],
        "PEE Empresarial":["Inicio_1", "Inicio_2", "Inicio_1"],
        "Precio lista":   [1780, 1780, 1780],
        "Naturaleza":     ["Empresarial", "Empresarial", "Sectorial"],
        "Tipo":           ["CU", "CU", "CU"],
    })


def test_valida_correctamente_df_limpio():
    alerts = validate_dataframe(_df_base(), "CU")
    errores = [a for a in alerts if a.level == "error"]
    assert len(errores) == 0


def test_detecta_columna_faltante():
    df = _df_base().drop(columns=["DNI"])
    alerts = validate_dataframe(df, "CU")
    codes = [a.code for a in alerts]
    assert "MISSING_COLUMNS" in codes
    error_alert = next(a for a in alerts if a.code == "MISSING_COLUMNS")
    assert error_alert.level == "error"


def test_detecta_duplicados():
    df = _df_base()
    df = pd.concat([df, df.iloc[[0]]], ignore_index=True)
    alerts = validate_dataframe(df, "CU")
    codes = [a.code for a in alerts]
    assert "DUPLICADOS" in codes


def test_detecta_precio_nulo():
    df = _df_base()
    df.loc[0, "Precio lista"] = np.nan
    df.loc[1, "Precio lista"] = np.nan
    alerts = validate_dataframe(df, "CU")
    precio_alerts = [a for a in alerts if a.code == "PRECIO_NULO"]
    assert len(precio_alerts) > 0


def test_auto_fix_elimina_duplicados():
    df = _df_base()
    df_dup = pd.concat([df, df.iloc[[0]]], ignore_index=True)
    df_fixed = apply_auto_fixes(df_dup)
    assert len(df_fixed) == len(df)


def test_auto_fix_limpia_espacios():
    df = _df_base()
    df.loc[0, "Programa"] = "  Gestión Financiera  "
    df_fixed = apply_auto_fixes(df)
    assert df_fixed.loc[0, "Programa"] == "Gestión Financiera"
