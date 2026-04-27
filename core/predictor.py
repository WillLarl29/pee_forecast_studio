"""
core/predictor.py — Loop expanding window + predicciones futuras.

Orquesta el pipeline completo de modelado:
1. Prepara datos (cleaner → consolidador → features → presence)
2. CV global para seleccionar mejor modelo
3. Loop expanding window (2024-I I1 → 2026-III I2)
4. Predicciones de programa individual (2026-II I2 y 2026-III I1/I2)
"""

import logging
import time
from typing import Callable, Optional

import numpy as np
import pandas as pd

from app.config import FEATS, NOMBRES_MODELOS, ORDEN_CONV
from core.cleaner      import limpiar_df_programas
from core.consolidator import consolidar
from core.features     import build_features
from core.metrics      import safe_mape
from core.models       import (
    cross_validate_all, entrenar_mejor,
    get_mejor_modelo, get_modelos, predecir_fila,
)
from core.presence     import construir_grid_presencia, calcular_stats_presencia
from core.stratifier   import estratificar_predicciones

log = logging.getLogger(__name__)

# ── Secuencia completa de pasos ───────────────────────────────
PASOS_SECUENCIA = [
    ("2024-I",   1, "Inicio_1"), ("2024-I",   2, "Inicio_2"),
    ("2024-II",  3, "Inicio_1"), ("2024-II",  4, "Inicio_2"),
    ("2024-III", 5, "Inicio_1"), ("2024-III", 6, "Inicio_2"),
    ("2024-IV",  7, "Inicio_1"), ("2024-IV",  8, "Inicio_2"),
    ("2024-V",   9, "Inicio_1"), ("2024-V",  10, "Inicio_2"),
    ("2025-I",   1, "Inicio_1"), ("2025-I",   2, "Inicio_2"),
    ("2025-II",  3, "Inicio_1"), ("2025-II",  4, "Inicio_2"),
    ("2025-III", 5, "Inicio_1"), ("2025-III", 6, "Inicio_2"),
    ("2025-IV",  7, "Inicio_1"), ("2025-IV",  8, "Inicio_2"),
    ("2025-V",   9, "Inicio_1"), ("2025-V",  10, "Inicio_2"),
    ("2026-I",   1, "Inicio_1"), ("2026-I",   2, "Inicio_2"),
    ("2026-II",  3, "Inicio_1"), ("2026-II",  4, "Inicio_2"),
    ("2026-III", 5, "Inicio_1"), ("2026-III", 6, "Inicio_2"),
]

# Pasos con data real disponible
PASOS_CON_DATA = {
    (c, i) for c, i, _ in PASOS_SECUENCIA
    if not (c == "2026-III")
    and not (c == "2026-II" and i == 4)   # data incompleta
}


def run_pipeline(state, on_progress: Callable):
    """
    Pipeline completo. Escribe resultados en state.results.

    on_progress(tipo, paso_actual, total_pasos, mensaje, ensemble)
    """
    cfg = state.config
    t0  = time.time()

    # ── Preparar datos ────────────────────────────────────────
    log.info("Iniciando pipeline de predicción")

    df_cu = limpiar_df_programas(state.load.df_cu_raw, cfg.tfidf_umbral)
    df_c5 = limpiar_df_programas(state.load.df_c5_raw, cfg.tfidf_umbral)

    cons_cu = consolidar(df_cu, group_nat=False)
    cons_c5 = consolidar(df_c5, group_nat=True)

    grid_cu = construir_grid_presencia(cons_cu)
    grid_c5 = construir_grid_presencia(cons_c5)
    ps_cu   = calcular_stats_presencia(grid_cu)
    ps_c5   = calcular_stats_presencia(grid_c5)

    df_ml_cu = build_features(cons_cu, ps_cu, group_nat=False)
    df_ml_c5 = build_features(cons_c5, ps_c5, group_nat=True)

    # ── CV global ─────────────────────────────────────────────
    cv_cu   = cross_validate_all(df_ml_cu, modelos_activos=cfg.modelos_activos)
    cv_c5   = cross_validate_all(df_ml_c5, modelos_activos=cfg.modelos_activos)
    mejor_cu = get_mejor_modelo(cv_cu)
    mejor_c5 = get_mejor_modelo(cv_c5)
    log.info(f"Mejor modelo CU: {mejor_cu} | C5: {mejor_c5}")

    # ── Loop expanding window ─────────────────────────────────
    res_cu = _expanding_loop(
        df_raw=df_cu, cons=cons_cu, tipo="CU",
        modelos_activos=cfg.modelos_activos,
        excluir=set(cfg.excluir_incompletas),
        on_progress=on_progress,
    )
    res_c5 = _expanding_loop(
        df_raw=df_c5, cons=cons_c5, tipo="C5",
        modelos_activos=cfg.modelos_activos,
        excluir=set(cfg.excluir_incompletas),
        on_progress=on_progress,
    )

    # ── Modelos finales para predicciones individuales ────────
    mod_cu_final, df_tr_cu = entrenar_mejor(df_ml_cu, mejor_cu)
    mod_c5_final, df_tr_c5 = entrenar_mejor(df_ml_c5, mejor_c5)

    # ── Predicciones futuras por programa ─────────────────────
    pred_cu_26ii_i2  = _predecir_inicio(cons_cu, mod_cu_final, "2026-II",  12, 4,  mejor_cu, False)
    pred_c5_26ii_i2  = _predecir_inicio(cons_c5, mod_c5_final, "2026-II",  12, 4,  mejor_c5, True)
    pred_cu_26iii_i1 = _predecir_inicio(cons_cu, mod_cu_final, "2026-III", 13, 5,  mejor_cu, False)
    pred_cu_26iii_i2 = _predecir_inicio(cons_cu, mod_cu_final, "2026-III", 13, 6,  mejor_cu, False)
    pred_c5_26iii_i1 = _predecir_inicio(cons_c5, mod_c5_final, "2026-III", 13, 5,  mejor_c5, True)
    pred_c5_26iii_i2 = _predecir_inicio(cons_c5, mod_c5_final, "2026-III", 13, 6,  mejor_c5, True)

    # Estratificar
    for df_p in [pred_cu_26ii_i2, pred_c5_26ii_i2,
                 pred_cu_26iii_i1, pred_cu_26iii_i2,
                 pred_c5_26iii_i1, pred_c5_26iii_i2]:
        estratificar_predicciones(df_p, grid_cu if "CU" in str(df_p) else grid_c5)

    # ── Análisis cursos no lanzados ───────────────────────────
    perdida_cu = _analisis_ausencias(cons_cu)

    # ── Guardar en state ──────────────────────────────────────
    r = state.results
    r.df_results_cu    = res_cu
    r.df_results_c5    = res_c5
    r.cv_cu            = cv_cu
    r.cv_c5            = cv_c5
    r.mejor_cu         = mejor_cu
    r.mejor_c5         = mejor_c5
    r.pred_cu_26ii     = pred_cu_26ii_i2
    r.pred_c5_26ii     = pred_c5_26ii_i2
    r.pred_cu_26iii_i1 = pred_cu_26iii_i1
    r.pred_cu_26iii_i2 = pred_cu_26iii_i2
    r.pred_c5_26iii_i1 = pred_c5_26iii_i1
    r.pred_c5_26iii_i2 = pred_c5_26iii_i2
    r.df_tr_cu         = df_tr_cu
    r.df_tr_c5         = df_tr_c5
    r.perdida_cu       = perdida_cu
    r.computed         = True

    state.training.elapsed_sec = time.time() - t0
    log.info(f"Pipeline completado en {state.training.elapsed_sec:.1f}s")


# ── Loop interno ──────────────────────────────────────────────

def _expanding_loop(
    df_raw: pd.DataFrame,
    cons: pd.DataFrame,
    tipo: str,
    modelos_activos: list,
    excluir: set,
    on_progress: Callable,
) -> pd.DataFrame:
    """
    Expanding window paso a paso.
    Cada paso entrena con todos los datos anteriores y predice el siguiente.
    """
    resultados   = []
    hist_alumnos = []
    X_train      = []
    y_train      = []
    total        = len(PASOS_SECUENCIA)

    for step_idx, (conv, inicio_num, inicio_lbl) in enumerate(PASOS_SECUENCIA):
        conv_num   = ORDEN_CONV[conv]
        tiene_real = (conv, inicio_num) in PASOS_CON_DATA

        # Datos reales del paso
        if tiene_real:
            sub         = df_raw[(df_raw["Convocatoria"] == conv) &
                                  (df_raw["inicio_num"]   == inicio_num)]
            alumnos_real = len(sub)
            n_prog       = sub["prog_std"].nunique() if "prog_std" in sub.columns else sub["Programa"].nunique()
            precio_med   = sub["precio"].median()
            ingreso_real = round(alumnos_real * (precio_med if not np.isnan(precio_med) else 0))
        else:
            alumnos_real = np.nan
            n_prog       = np.nan
            ingreso_real = np.nan
            precio_med   = np.nan

        # Feature vector del paso
        n  = len(hist_alumnos)
        ph = np.array(hist_alumnos, dtype=float)
        frow = {
            "conv_num"      : conv_num,
            "inicio_num"    : inicio_num,
            "tipo_inicio"   : 1 if inicio_num % 2 != 0 else 2,
            "n_lanzamientos": n,
            "prom_hist"     : ph.mean()                              if n > 0 else 0,
            "med_hist"      : float(np.median(ph))                   if n > 0 else 0,
            "std_hist"      : ph.std()                               if n > 1 else 0,
            "lag1"          : ph[-1]                                 if n >= 1 else 0,
            "lag2"          : ph[-2]                                 if n >= 2 else 0,
            "tendencia"     : float(np.polyfit(range(n), ph, 1)[0]) if n >= 3 else 0,
            "n_ausencias_consecutivas": 0,
            "tasa_presencia"          : 0.0,
            "conv_desde_debut"        : 0,
            "conv_desde_ultima"       : 0,
            "estado_anterior"         : 0,
        }

        # Predicciones de los 5 modelos
        preds_ind = {}
        if len(X_train) >= 1:
            X_tr   = pd.DataFrame(X_train)[FEATS]
            y_tr   = np.array(y_train, dtype=float)
            X_pred = pd.DataFrame([frow])[FEATS]
            for nombre in modelos_activos:
                try:
                    mod = get_modelos()[nombre]
                    mod.fit(X_tr, y_tr)
                    preds_ind[nombre] = int(round(max(0, mod.predict(X_pred)[0])))
                except Exception:
                    preds_ind[nombre] = np.nan
        else:
            for nombre in modelos_activos:
                preds_ind[nombre] = np.nan

        # Ensemble: mediana de los modelos activos
        vals     = [v for v in preds_ind.values() if not pd.isna(v)]
        ensemble = int(round(np.median(vals))) if vals else np.nan

        # Precio para ingreso predicho
        p_med = df_raw[df_raw["inicio_num"] == inicio_num]["precio"].median()
        if pd.isna(p_med):
            p_med = df_raw["precio"].median()
        ingreso_pred = round(ensemble * p_med) if not pd.isna(ensemble) else np.nan

        # MAPE individual
        mapes_ind = {
            nm: safe_mape(alumnos_real, preds_ind[nm])
            if tiene_real and not pd.isna(preds_ind.get(nm, np.nan)) else np.nan
            for nm in modelos_activos
        }
        mape_ens = safe_mape(alumnos_real, ensemble) if tiene_real else np.nan

        fila = {
            "Naturaleza"              : tipo,
            "Convocatoria"            : conv,
            "Inicio"                  : inicio_lbl,
            "Tiene Data Real"         : tiene_real,
            "Alumnos Reales"          : int(alumnos_real) if not pd.isna(alumnos_real) else np.nan,
            "Alumnos Predichos"       : ensemble,
            "Cursos"                  : int(n_prog) if not pd.isna(n_prog) else np.nan,
            "Ingreso Real (S/.)"      : ingreso_real,
            "Ingreso Predicho (S/.)"  : ingreso_pred,
            "% MAPE Ensemble"         : round(mape_ens, 2) if not pd.isna(mape_ens) else np.nan,
            **{f"Pred {nm}":    preds_ind.get(nm, np.nan) for nm in modelos_activos},
            **{f"MAPE {nm} %":  round(mapes_ind[nm], 2) if not pd.isna(mapes_ind[nm]) else np.nan
               for nm in modelos_activos},
        }
        resultados.append(fila)

        # Actualizar historial
        es_incompleto = (conv, inicio_num) in excluir
        val_hist = alumnos_real if (tiene_real and not pd.isna(alumnos_real)) else ensemble
        hist_alumnos.append(val_hist if not pd.isna(val_hist) else 0)
        if tiene_real and not pd.isna(alumnos_real) and not es_incompleto:
            X_train.append(frow)
            y_train.append(alumnos_real)

        # Callback de progreso hacia la UI
        on_progress(
            tipo     = tipo,
            paso     = step_idx + 1,
            total    = total,
            mensaje  = f"{conv} {inicio_lbl} — Ensemble: {ensemble}",
            ensemble = ensemble,
            mape     = mape_ens,
        )

    return pd.DataFrame(resultados)


# ── Predicción por programa ───────────────────────────────────

def _predecir_inicio(
    cons: pd.DataFrame,
    mod,
    conv_label: str,
    conv_num_val: int,
    inicio_num: int,
    mejor: str,
    group_nat: bool,
) -> pd.DataFrame:
    """Genera predicciones individuales por programa para una conv/inicio."""
    tipo   = 1 if inicio_num % 2 != 0 else 2
    gk     = ["Naturaleza", "prog_std"] if group_nat else ["prog_std"]
    rows   = []

    for keys, grp in cons.groupby(gk):
        grp   = grp.sort_values(["conv_num", "inicio_num"])
        n     = len(grp)
        hm    = grp["Matriculados"].values
        prom  = hm.mean()
        med   = float(np.median(hm))
        std   = hm.std() if n > 1 else 0.0
        lag1  = hm[-1]
        lag2  = hm[-2] if n >= 2 else lag1
        tend  = float(np.polyfit(range(n), hm, 1)[0]) if n >= 3 else 0.0

        frow = {
            "conv_num"      : conv_num_val,
            "inicio_num"    : inicio_num,
            "tipo_inicio"   : tipo,
            "n_lanzamientos": n,
            "prom_hist"     : prom,
            "med_hist"      : med,
            "std_hist"      : std,
            "lag1"          : lag1,
            "lag2"          : lag2,
            "tendencia"     : tend,
            "n_ausencias_consecutivas": 0,
            "tasa_presencia"          : 0.0,
            "conv_desde_debut"        : 0,
            "conv_desde_ultima"       : 0,
            "estado_anterior"         : 0,
        }
        pv, met = predecir_fila(mod, frow, n, prom, mejor)
        conf    = "Alta" if n >= 5 else ("Media" if n >= 3 else "Baja")
        nat     = keys[0] if group_nat else grp["Naturaleza"].iloc[-1]
        prog    = keys[1] if group_nat else keys

        rows.append({
            "Programa"         : grp["Programa_canon"].iloc[-1],
            "prog_std"         : prog,
            "Naturaleza"       : nat,
            "Convocatoria"     : conv_label,
            "Inicio"           : "Inicio_1" if tipo == 1 else "Inicio_2",
            "inicio_num"       : inicio_num,
            "Matriculados_pred": pv,
            "Precio_medio"     : grp["Precio_medio"].mean(),
            "Ingreso_estimado" : int(round(pv * grp["Precio_medio"].mean())),
            "N_lanzamientos"   : n,
            "Confianza"        : conf,
            "Metodo"           : met,
            "Data_fuente"      : str(grp["conv_inicio_label"].tolist()),
        })

    return (
        pd.DataFrame(rows)
        .sort_values("Matriculados_pred", ascending=False)
        .reset_index(drop=True)
    )


# ── Análisis ausencias ────────────────────────────────────────

def _analisis_ausencias(cons: pd.DataFrame) -> pd.DataFrame:
    """Calcula ingreso potencial perdido por cursos no lanzados."""
    convs    = cons["Convocatoria"].unique().tolist()
    progs    = cons["prog_std"].unique()
    presencia = cons.groupby(["prog_std", "Convocatoria"]).size().reset_index(name="p")
    presencia["p"] = 1

    grid = pd.MultiIndex.from_product(
        [progs, convs], names=["prog_std", "Convocatoria"]
    ).to_frame(index=False)
    grid  = grid.merge(presencia, on=["prog_std", "Convocatoria"], how="left").fillna({"p": 0})
    aparic = grid.groupby("prog_std")["p"].sum()
    ph     = aparic[aparic >= 2].index

    aus    = grid[(grid["p"] == 0) & (grid["prog_std"].isin(ph))].copy()
    prom_p = cons.groupby("prog_std")["Matriculados"].mean().rename("mat_pot")
    prec_p = cons.groupby("prog_std")["Precio_medio"].mean()

    aus = aus.merge(prom_p, on="prog_std", how="left").merge(prec_p, on="prog_std", how="left")
    aus["mat_pot"]     = aus["mat_pot"].fillna(0).round(0).astype(int)
    aus["ingreso_pot"] = (aus["mat_pot"] * aus["Precio_medio"]).round(0)

    perdida = (
        aus.groupby("prog_std")["ingreso_pot"]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )
    return perdida
