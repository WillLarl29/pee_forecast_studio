"""
core/cleaner_tfidf.py — Agrupación de nombres con TF-IDF + similitud coseno.

Bloque 3 del pipeline de limpieza:
  - Vectoriza los nombres limpios con TF-IDF (unigramas + bigramas)
  - Calcula similitud coseno entre todos los pares
  - Agrupa usando Union-Find con dos condiciones:
      1. coseno ≥ umbral
      2. tokens numéricos compatibles (G2 ≠ II ≠ sin número)
  - El nombre canónico de cada grupo es el más corto
"""

import logging
from collections import defaultdict

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from core.cleaner_key import tokens_numericos_compatibles

log = logging.getLogger(__name__)


# ── TF-IDF ────────────────────────────────────────────────────

def construir_tfidf_matrix(nombres: list[str]):
    """
    Vectoriza una lista de nombres limpios con TF-IDF.

    Configuración:
    - analyzer='word'       → tokens por palabra
    - ngram_range=(1, 2)    → unigramas + bigramas
                              'supply chain' como bigrama pesa más que
                              'supply' y 'chain' por separado
    - min_df=1              → incluir todos los términos (corpus pequeño ~400 nombres)
    - sublinear_tf=True     → log(tf) suaviza términos muy frecuentes

    Retorna:
        vectorizer  → para serializar en cache y reusar
        matrix      → sparse matrix (n × n_términos)
    """
    vectorizer = TfidfVectorizer(
        analyzer="word",
        ngram_range=(1, 2),
        min_df=1,
        sublinear_tf=True,
    )
    matrix = vectorizer.fit_transform(nombres)
    return vectorizer, matrix


def calcular_similitud_coseno(matrix) -> np.ndarray:
    """
    Calcula la matriz de similitud coseno entre todos los pares.
    Para n=400 el resultado es 400×400 (~1.3 MB), completamente manejable.
    La diagonal siempre es 1.0.
    """
    return cosine_similarity(matrix, dense_output=True)


# ── Union-Find ────────────────────────────────────────────────

class _UnionFind:
    """Union-Find con path compression para grupos transitivos."""

    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, x: int, y: int):
        px, py = self.find(x), self.find(y)
        if px != py:
            self.parent[px] = py


# ── API pública ───────────────────────────────────────────────

def agrupar_por_tfidf(
    nombres_limpios: list[str],
    umbral_coseno: float = 0.92,
) -> dict[str, str]:
    """
    Agrupa nombres similares y retorna un mapeo {nombre → canónico}.

    Algoritmo:
    1. Vectorizar con TF-IDF
    2. Calcular coseno entre todos los pares O(n²) — viable para n<1000
    3. Para cada par con coseno ≥ umbral: verificar compatibilidad numérica
    4. Union-Find construye grupos transitivos
    5. Canónico = nombre más corto del grupo (heurística: más corto = más limpio)

    Garantías:
    - 'supply chain management' ≠ 'supply chain management g2'
      (tokens numéricos incompatibles: {} ≠ {'g2'})
    - 'business intelligence' == 'Business intelligence'
      (mismo resultado después del pipeline mecánico)

    Args:
        nombres_limpios: lista de strings ya procesados por programa_limpio()
        umbral_coseno:   similitud mínima para considerar agrupación (default 0.92)

    Returns:
        dict {nombre_limpio → nombre_canónico_del_grupo}
    """
    if not nombres_limpios:
        return {}

    # Únicos preservando orden
    uniq = list(dict.fromkeys(n for n in nombres_limpios if n))

    if len(uniq) == 1:
        return {uniq[0]: uniq[0]}

    _, matrix = construir_tfidf_matrix(uniq)
    sim       = calcular_similitud_coseno(matrix)

    uf = _UnionFind(len(uniq))

    for i in range(len(uniq)):
        for j in range(i + 1, len(uniq)):
            if sim[i, j] >= umbral_coseno:
                if tokens_numericos_compatibles(uniq[i], uniq[j]):
                    uf.union(i, j)
                    log.debug(
                        f"Agrupados [{sim[i,j]:.3f}]: "
                        f"'{uniq[i]}' → '{uniq[j]}'"
                    )

    # Construir grupos y elegir canónico
    grupos: dict[int, list[str]] = defaultdict(list)
    for i, nombre in enumerate(uniq):
        grupos[uf.find(i)].append(nombre)

    mapeo: dict[str, str] = {}
    for _, miembros in grupos.items():
        canonico = min(miembros, key=len)
        for m in miembros:
            mapeo[m] = canonico

    n_grupos   = len(grupos)
    n_total    = len(uniq)
    reduccion  = 1 - n_grupos / n_total if n_total > 0 else 0
    log.info(
        f"TF-IDF agrupación: {n_total} nombres únicos → "
        f"{n_grupos} grupos ({reduccion:.1%} reducción)"
    )
    return mapeo
