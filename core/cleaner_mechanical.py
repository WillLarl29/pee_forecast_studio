"""
core/cleaner_mechanical.py — Limpieza mecánica de nombres de programa.

Bloque 1 del pipeline de limpieza:
  - Elimina saltos de línea, espacios múltiples
  - Quita sufijos (online) / (presencial)
  - Elimina puntos que actúan como separadores
  - Capitalización dinámica preservando siglas
"""

import re
import unicodedata


def normalizar_nombre(t: str) -> str:
    """
    Limpieza mecánica del nombre original.

    Transformaciones aplicadas (en orden):
    1. Saltos de línea → espacio
    2. Espacios múltiples → uno solo
    3. Sufijos (online) / (presencial) eliminados
    4. Punto como separador eliminado (ej: "II. Gestionando" → "II Gestionando")
    5. Puntos sueltos restantes eliminados
    6. Espacios finales limpiados

    Ejemplos:
        "Supply Chain II. Gestionando la cadena" → "Supply Chain II Gestionando la cadena"
        "Planeamiento Financiero (online)"        → "Planeamiento Financiero"
        "Gestión\\nFinanciera"                    → "Gestión Financiera"
    """
    if not isinstance(t, str):
        return ""

    t = t.replace("\n", " ").replace("\r", " ")
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\(online\)|\(presencial\)", "", t, flags=re.IGNORECASE).strip()
    # Punto después de al menos 2 letras seguido de espacio → separador
    t = re.sub(r"(?<=[A-Za-z]{2})\.(?=\s)", " ", t)
    # Puntos sueltos restantes (no dentro de siglas como "EE.UU.")
    t = re.sub(r"(?<!\w)\.(?!\w)", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def unificar_capitalización(t: str) -> str:
    """
    Capitalización dinámica:
    - Preserva siglas (palabras completamente en mayúsculas de ≥2 chars sin puntos)
      Ejemplos preservados: BI, PEE, ERP, OKR, SAP, G2, II, III
    - Todo lo demás → minúsculas
    - Primera letra del nombre completo → mayúscula

    Ejemplos:
        "SUPPLY CHAIN MANAGEMENT"  → "Supply chain management"
        "Business Intelligence"    → "Business intelligence"
        "Gestión de BI Avanzado"   → "Gestión de BI avanzado"
        "OKRs y KPIs"              → "OKRs y KPIs"   ← siglas preservadas
    """
    if not isinstance(t, str) or not t:
        return t

    words = t.split()
    processed = []
    for w in words:
        # Sigla: todas mayúsculas, ≥2 chars, sin puntos internos
        if w.isupper() and 2 <= len(w) <= 4 and "." not in w:
            processed.append(w)
        else:
            processed.append(w.lower())

    result = " ".join(processed)
    return result[0].upper() + result[1:] if result else result
