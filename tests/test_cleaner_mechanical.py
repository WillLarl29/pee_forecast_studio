"""tests/test_cleaner_mechanical.py"""
import pytest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.cleaner_mechanical import normalizar_nombre, unificar_capitalización


def test_quita_salto_linea():
    assert normalizar_nombre("Gestión\nFinanciera") == "Gestión Financiera"

def test_quita_online():
    assert normalizar_nombre("Planeamiento Financiero (online)") == "Planeamiento Financiero"

def test_quita_presencial():
    assert normalizar_nombre("Planeamiento Financiero (presencial)") == "Planeamiento Financiero"

def test_quita_punto_separador():
    assert normalizar_nombre("Supply Chain II. Gestionando") == "Supply Chain II Gestionando"

def test_quita_espacios_multiples():
    assert normalizar_nombre("Gestión   Financiera") == "Gestión Financiera"

def test_capitaliza_primera_letra():
    assert unificar_capitalización("gestión financiera") == "Gestión financiera"

def test_preserva_sigla_bi():
    result = unificar_capitalización("Gestión de BI Avanzado")
    assert "BI" in result

def test_preserva_sigla_pee():
    result = unificar_capitalización("Diploma PEE Avanzado")
    assert "PEE" in result

def test_mayusculas_completas_capitaliza():
    # Palabras largas en caps (>5 chars) se tratan como nombres propios → lowercase + cap inicial
    result = unificar_capitalización("SUPPLY CHAIN MANAGEMENT")
    assert result == "Supply chain management"

def test_siglas_cortas_se_preservan():
    # Siglas reales (<=5 chars) se preservan
    result = unificar_capitalización("Gestión de BI y ERP avanzado")
    assert "BI" in result
    assert "ERP" in result
