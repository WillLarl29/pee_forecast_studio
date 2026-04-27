"""tests/test_cleaner_key.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.cleaner_key import programa_limpio, extraer_tokens_numericos, tokens_numericos_compatibles


def test_conserva_no():
    a = programa_limpio("Ciencia de datos para no especialistas")
    b = programa_limpio("Ciencia de datos para especialistas")
    assert a != b
    assert "no" in a
    assert "no" not in b

def test_conserva_g2():
    result = programa_limpio("Supply Chain Management G2")
    assert "g2" in result

def test_conserva_ii():
    result = programa_limpio("Supply Chain Management II Gestionando")
    assert "ii" in result

def test_quita_stopwords():
    result = programa_limpio("Gestión de la cadena de suministro")
    # Verificar que 'de' y 'la' no aparecen como palabras sueltas
    palabras = result.split()
    assert "de" not in palabras
    assert "la" not in palabras

def test_tokens_numericos_g2():
    assert extraer_tokens_numericos("supply chain management g2") == frozenset({"g2"})

def test_tokens_numericos_vacio():
    assert extraer_tokens_numericos("supply chain management") == frozenset()

def test_compatibles_ambos_sin_numero():
    assert tokens_numericos_compatibles("gestion financiera", "gestion financiera avanzada") is True

def test_incompatibles_g2_vs_sin_numero():
    assert tokens_numericos_compatibles("supply chain management g2", "supply chain management") is False

def test_incompatibles_g2_vs_ii():
    assert tokens_numericos_compatibles("supply chain management g2", "supply chain management ii") is False
