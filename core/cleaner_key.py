"""
core/cleaner_key.py — Generación de la clave de agrupación.

Bloque 2 del pipeline de limpieza:
  - Genera 'Programa Limpio': clave normalizada sin acentos,
    sin stopwords (excepto 'no'), con números conservados
  - Extrae tokens numéricos para usarlos como llave de separación
    obligatoria en el TF-IDF (G2, II, III no se mezclan)
"""

import re
import unicodedata

from app.config import STOPWORDS


def programa_limpio(t: str) -> str:
    """
    Genera la clave de agrupación para TF-IDF.

    Transformaciones:
    1. Minúsculas
    2. Elimina acentos (NFD)
    3. Conserva letras, números y espacios — los números distinguen
       variantes de un mismo curso: 'G2', 'II', '2', etc.
    4. Elimina stopwords EXCEPTO 'no'
       → 'Ciencia de datos para no especialistas' ≠
          'Ciencia de datos para especialistas'

    Ejemplos:
        "Supply Chain Management G2"              → "supply chain management g2"
        "Supply Chain Management II Gestionando"  → "supply chain management ii gestionando cadena"
        "Ciencia de datos para no especialistas"  → "ciencia datos no especialistas"
        "Ciencia de datos para especialistas"     → "ciencia datos especialistas"
    """
    if not isinstance(t, str):
        return ""

    t = t.lower()
    # Eliminar acentos
    t = "".join(
        c for c in unicodedata.normalize("NFD", t)
        if unicodedata.category(c) != "Mn"
    )
    # Conservar letras, números y espacios
    t = re.sub(r"[^a-z0-9\s]", "", t)
    # Eliminar stopwords (sin 'no')
    return " ".join(w for w in t.split() if w not in STOPWORDS)


def extraer_tokens_numericos(texto: str) -> frozenset:
    """
    Extrae tokens que contienen al menos un dígito.
    Se usan como llave de separación obligatoria en TF-IDF.

    Ejemplos:
        "supply chain management g2"    → frozenset({'g2'})
        "supply chain management ii"    → frozenset()   ← 'ii' sin dígitos
        "gestion financiera 2024"       → frozenset({'2024'})
        "supply chain management"       → frozenset()
    """
    return frozenset(t for t in texto.split() if re.search(r"\d", t))


def tokens_numericos_compatibles(a: str, b: str) -> bool:
    """
    Determina si dos nombres pueden agruparse según sus tokens numéricos.

    Regla:
    - Ninguno tiene tokens numéricos      → compatible (ambos sin ID)
    - Ambos tienen tokens idénticos       → compatible
    - Uno tiene y el otro no              → NO compatible
    - Ambos tienen pero distintos         → NO compatible

    Ejemplos:
        ('scm', 'scm')                → True
        ('scm g2', 'scm g2')          → True
        ('scm g2', 'scm')             → False
        ('scm g2', 'scm 2')           → False
        ('gestion financiera', ...)   → True (sin números)
    """
    ta = extraer_tokens_numericos(a)
    tb = extraer_tokens_numericos(b)

    if not ta and not tb:
        return True         # ninguno tiene identificador numérico
    return ta == tb         # deben ser exactamente iguales
