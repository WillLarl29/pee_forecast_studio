"""
core/cleaner.py — Orquestador del pipeline completo de limpieza de nombres.

Llama en orden a los tres módulos especializados:
  1. cleaner_mechanical  → normalizar_nombre + unificar_capitalización
  2. cleaner_key         → programa_limpio (clave sin stopwords, con números)
  3. cleaner_tfidf       → agrupación TF-IDF + coseno + Union-Find

Columnas que genera sobre el DataFrame de entrada:
  Programa_orig   → nombre original sin tocar (trazabilidad)
  Programa        → nombre limpio y capitalizado
  Programa Limpio → clave de agrupación (sin stopwords, sin acentos)
  prog_std        → clave canónica del grupo TF-IDF
  Programa_canon  → nombre legible del canónico (el más frecuente del grupo)
"""

import logging
import pandas as pd

from core.cleaner_mechanical import normalizar_nombre, unificar_capitalización
from core.cleaner_key        import programa_limpio
from core.cleaner_tfidf      import agrupar_por_tfidf

log = logging.getLogger(__name__)


def limpiar_df_programas(
    df: pd.DataFrame,
    umbral_coseno: float = 0.92,
) -> pd.DataFrame:
    """
    Pipeline completo de limpieza aplicado sobre la columna 'Programa'.

    Pasos:
    1. Guardar original en Programa_orig
    2. Limpieza mecánica: normalizar_nombre()
    3. Capitalización dinámica: unificar_capitalización()
    4. Generar clave: programa_limpio()   → columna 'Programa Limpio'
    5. Agrupación TF-IDF                 → columna 'prog_std'
    6. Nombre canónico legible            → columna 'Programa_canon'

    Args:
        df:             DataFrame con columna 'Programa'
        umbral_coseno:  similitud mínima para agrupar (default 0.92)

    Returns:
        DataFrame con las 5 columnas nuevas añadidas
    """
    df = df.copy()
    log.info(f"Iniciando limpieza — {df['Programa'].nunique()} programas únicos")

    # Paso 1: guardar original
    df["Programa_orig"] = df["Programa"]

    # Paso 2: limpieza mecánica
    df["Programa"] = df["Programa"].apply(normalizar_nombre)

    # Paso 3: capitalización dinámica
    df["Programa"] = df["Programa"].apply(unificar_capitalización)

    # Paso 4: clave de agrupación
    df["Programa Limpio"] = df["Programa"].apply(programa_limpio)

    # Paso 5: TF-IDF agrupa variantes
    nombres_uniq = df["Programa Limpio"].dropna().unique().tolist()
    mapeo_tfidf  = agrupar_por_tfidf(nombres_uniq, umbral_coseno)
    df["prog_std"] = df["Programa Limpio"].map(mapeo_tfidf)

    # Paso 6: nombre canónico = el más frecuente en el grupo
    nombre_canon = (
        df.groupby("prog_std")["Programa"]
        .agg(lambda x: x.value_counts().index[0])
    )
    df["Programa_canon"] = df["prog_std"].map(nombre_canon)

    n_antes  = df["Programa_orig"].nunique()
    n_despues= df["prog_std"].nunique()
    log.info(
        f"Limpieza completada — "
        f"{n_antes} nombres originales → {n_despues} grupos canónicos"
    )
    return df
