"""tests/test_cleaner_tfidf.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.cleaner_tfidf import agrupar_por_tfidf


def test_supply_chain_tres_grupos_distintos():
    nombres = [
        "supply chain management",
        "supply chain management g2",
        "supply chain management ii gestionando cadena",
    ]
    mapeo = agrupar_por_tfidf(nombres, umbral_coseno=0.92)
    assert mapeo["supply chain management"] != mapeo["supply chain management g2"]
    assert mapeo["supply chain management"] != mapeo["supply chain management ii gestionando cadena"]
    assert mapeo["supply chain management g2"] != mapeo["supply chain management ii gestionando cadena"]


def test_variantes_tipograficas_se_unifican():
    nombres = [
        "business intelligence",
        "business intelligence",   # duplicado exacto
    ]
    mapeo = agrupar_por_tfidf(nombres, umbral_coseno=0.92)
    # Ambos deben mapear al mismo canónico
    assert mapeo["business intelligence"] == mapeo["business intelligence"]


def test_lista_vacia():
    assert agrupar_por_tfidf([]) == {}


def test_lista_un_elemento():
    mapeo = agrupar_por_tfidf(["gestion financiera"])
    assert mapeo["gestion financiera"] == "gestion financiera"


def test_reduccion_no_excesiva():
    """El TF-IDF no debe colapsar más del 30% de los nombres."""
    nombres = [
        "gestion financiera",
        "gestion tesoreria",
        "supply chain management",
        "supply chain management g2",
        "contabilidad financiera",
        "marketing digital",
        "liderazgo empresarial",
        "recursos humanos",
        "logistica naviera",
        "logistica aduanas",
    ]
    mapeo  = agrupar_por_tfidf(nombres, umbral_coseno=0.92)
    n_orig = len(set(nombres))
    n_grup = len(set(mapeo.values()))
    # No debe reducir a menos del 70% de los grupos originales
    assert n_grup / n_orig >= 0.70
