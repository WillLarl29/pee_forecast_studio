"""
core/exporter.py — Construcción del Excel final con openpyxl.

Recibe el AppState con todos los resultados calculados
y escribe el Excel con las 9+ hojas con formato profesional.
Cada hoja tiene su propia función. exporter.py las orquesta.
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.config import MIN_SIZE_EXCEL_BYTES
from core.metrics import mape_por_convocatoria, mape_por_year

log = logging.getLogger(__name__)


# ── Helpers de estilo ─────────────────────────────────────────

def _sd(s="thin"):
    return Side(border_style=s, color="BFBFBF")

BT = Border(left=_sd(), right=_sd(), top=_sd(), bottom=_sd())
BM = Border(left=_sd("medium"), right=_sd("medium"),
            top=_sd("medium"), bottom=_sd("medium"))

def xfill(h):       return PatternFill("solid", fgColor=h)
def xfw(sz=10, c="FFFFFF", b=True):
    return Font(name="Arial", bold=b, color=c, size=sz)
def xfn(sz=10, c="000000", b=False, i=False):
    return Font(name="Arial", bold=b, italic=i, color=c, size=sz)
def xal(h="center", v="center", w=False):
    return Alignment(horizontal=h, vertical=v, wrap_text=w)

C = dict(
    DARK="1F3864", BLUE="2E75B6", LBLUE="BDD7EE",
    PRED="E2EFDA", PRED2="DAEFD5", GRAY="F2F2F2",
    GREEN="C6EFCE", YELL="FFEB9C", RED="FFC7CE",
    PRPL="7030A0", PLBL="D9B3FF", ORG="833C00",
    I1="1B4F72",   I2="117864",
)

def sc(ws, r, c, v, fnt=None, aln=None, fil=None, brd=None, fmt=None):
    cell = ws.cell(row=r, column=c, value=v)
    if fnt: cell.font      = fnt
    if aln: cell.alignment = aln
    if fil: cell.fill      = fil
    if brd: cell.border    = brd
    if fmt: cell.number_format = fmt
    return cell

def sem(pct):
    if pct is None or (isinstance(pct, float) and np.isnan(pct)):
        return None
    if pct <= 15: return xfill(C["GREEN"])
    if pct <= 30: return xfill(C["YELL"])
    return xfill(C["RED"])

def conf_fill(c):
    return (xfill(C["GREEN"]) if c == "Alta"
            else xfill(C["YELL"]) if c == "Media"
            else xfill(C["RED"]))


# ── Hojas ─────────────────────────────────────────────────────

def _hoja_metricas(wb, sheet_name, df_res, df_cv, mejor, tipo_lbl, color_hdr):
    """Métricas CU o C5: CV + tabla por convocatoria + MAPE por año."""
    ws = wb.create_sheet(sheet_name)
    nc = 21

    ws.merge_cells(f"A1:{get_column_letter(nc)}1")
    sc(ws, 1, 1, f"MODELO PREDICTIVO — {tipo_lbl} | MÉTRICAS Y VALIDACIÓN",
       fnt=Font(name="Arial", bold=True, color="FFFFFF", size=12),
       aln=xal(), fil=xfill(C["DARK"]))
    ws.row_dimensions[1].height = 22

    # Tabla CV
    ws.merge_cells(f"A3:{get_column_letter(nc)}3")
    sc(ws, 3, 1, "COMPARATIVA DE MODELOS (TimeSeriesSplit, 5 folds)",
       fnt=xfw(10), aln=xal(), fil=xfill(color_hdr))
    for c, h in enumerate(["Modelo", "MAE", "MAPE %", "RMSE", "R²", "Resultado"], 1):
        hdr_fil = xfill(C["LBLUE"]) if color_hdr == C["BLUE"] else xfill(C["PLBL"])
        sc(ws, 4, c, h, fnt=xfw(9), aln=xal(), fil=hdr_fil, brd=BT)
    ws.row_dimensions[4].height = 18

    for i, (nom, vals) in enumerate(df_cv.to_dict("index").items()):
        r  = 5 + i
        es = nom == mejor
        ff = xfill(C["PRED"]) if es else (xfill(C["GRAY"]) if i % 2 else None)
        sc(ws, r, 1, nom,              fnt=xfn(9, b=es), aln=xal(), fil=ff, brd=BT)
        sc(ws, r, 2, round(vals["MAE"],  3), fnt=xfn(9), aln=xal(), fil=ff, brd=BT, fmt="0.000")
        sc(ws, r, 3, round(vals["MAPE"], 4), fnt=xfn(9), aln=xal(), fil=ff, brd=BT, fmt="0.0000")
        sc(ws, r, 4, round(vals["RMSE"], 3), fnt=xfn(9), aln=xal(), fil=ff, brd=BT, fmt="0.000")
        sc(ws, r, 5, round(vals["R2"],   3), fnt=xfn(9), aln=xal(), fil=ff, brd=BT, fmt="0.000")
        sc(ws, r, 6, "✅ SELECCIONADO" if es else "",
           fnt=xfn(9, "375623", True), aln=xal(), fil=ff, brd=BT)
        ws.row_dimensions[r].height = 16

    # Tabla métricas por convocatoria
    mc = mape_por_convocatoria(df_res)
    r0 = 12
    ws.merge_cells(f"A{r0}:{get_column_letter(nc)}{r0}")
    sc(ws, r0, 1, f"MÉTRICAS POR CONVOCATORIA — {tipo_lbl.split(' ')[0]}",
       fnt=xfw(10), aln=xal(), fil=xfill(color_hdr))
    col_lbl = "Cursos" if tipo_lbl.startswith("CU") else "Diplomas"
    main_hdrs = [
        "Naturaleza", "Convocatoria", "Inicio", "Tiene Data Real",
        "Alumnos Reales", "Alumnos Predichos", col_lbl,
        "Ingreso Real (S/.)", "Ingreso Predicho (S/.)", "% MAPE Ensemble",
        "Pred LinearRegression", "Pred Ridge", "Pred RandomForest",
        "Pred GradientBoosting", "Pred XGBoost",
        "MAPE LinearRegression %", "MAPE Ridge %", "MAPE RandomForest %",
        "MAPE GradientBoosting %", "MAPE XGBoost %",
    ]
    hdr_fil = xfill(C["LBLUE"]) if color_hdr == C["BLUE"] else xfill(C["PLBL"])
    for c, h in enumerate(main_hdrs, 1):
        sc(ws, r0 + 1, c, h, fnt=xfw(9), aln=xal("center", "center", True),
           fil=hdr_fil, brd=BT)
    ws.row_dimensions[r0 + 1].height = 30

    for i, row in df_res.iterrows():
        r  = r0 + 2 + i
        ff = xfill(C["GRAY"]) if i % 2 == 0 else None
        for c_idx, hdr in enumerate(main_hdrs, 1):
            col = hdr if hdr != col_lbl else "Cursos"
            val = row.get(col, np.nan)
            fmt = None
            fil = ff
            if hdr in ("Ingreso Real (S/.)", "Ingreso Predicho (S/.)"): fmt = "#,##0"
            elif hdr in ("Alumnos Reales", "Alumnos Predichos", col_lbl): fmt = "#,##0"
            elif "MAPE" in hdr and "%" in hdr:
                if not pd.isna(val):
                    fil = sem(val)
                    fmt = "0.00"
                else:
                    val = None
            if isinstance(val, float) and np.isnan(val): val = None
            sc(ws, r, c_idx, val, fnt=xfn(9), aln=xal(), fil=fil, brd=BT, fmt=fmt)
        ws.row_dimensions[r].height = 15

    # MAPE por año
    my = mape_por_year(df_res)
    ry = r0 + 2 + len(df_res) + 2
    ws.merge_cells(f"A{ry}:{get_column_letter(nc)}{ry}")
    sc(ws, ry, 1, f"MAPE POR AÑO — {tipo_lbl.split(' ')[0]} (% error promedio anual)",
       fnt=xfw(10), aln=xal(), fil=xfill(color_hdr))
    ry += 1
    for c, h in enumerate(["Naturaleza", "Año", "MAPE %", "MAE", "Total Real", "Total Predicho"], 1):
        sc(ws, ry, c, h, fnt=xfw(9), aln=xal(), fil=hdr_fil, brd=BT)
    ws.row_dimensions[ry].height = 18
    ry += 1
    for i, row in my.iterrows():
        r  = ry + i
        mv = row["MAPE %"]
        sc(ws, r, 1, row["Naturaleza"],    fnt=xfn(9, b=True), aln=xal(), brd=BT)
        sc(ws, r, 2, str(row["Año"]),      fnt=xfn(9), aln=xal(), fil=sem(mv), brd=BT)
        sc(ws, r, 3, mv,                   fnt=xfn(9, b=True), aln=xal(), fil=sem(mv), brd=BT, fmt="0.00")
        sc(ws, r, 4, row["MAE"],           fnt=xfn(9), aln=xal(), brd=BT, fmt="0.00")
        sc(ws, r, 5, int(row["Total Real"]),    fnt=xfn(9), aln=xal(), brd=BT, fmt="#,##0")
        sc(ws, r, 6, int(row["Total Predicho"]),fnt=xfn(9), aln=xal(), brd=BT, fmt="#,##0")
        ws.row_dimensions[r].height = 16

    # Leyenda
    rl = ry + len(my) + 2
    for c, t, col in [(1, "Leyenda:", C["GRAY"]), (2, "≤15% Bueno", C["GREEN"]),
                      (3, "15-30% Regular", C["YELL"]), (4, ">30% Alto", C["RED"])]:
        sc(ws, rl, c, t, fnt=xfn(9, b=(c == 1)), aln=xal(), fil=xfill(col), brd=BT)

    widths = [14, 14, 12, 14, 14, 16, 10, 18, 20, 15, 15, 10, 15, 17, 12, 18, 12, 16, 18, 12]
    for ci, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(ci)].width = w
    return ws


def _hoja_predicciones(wb, sheet_name, pred_df, tipo_lbl, mejor, color_hdr):
    """Hoja de predicciones 2026-II Inicio_2."""
    ws  = wb.create_sheet(sheet_name)
    tot = pred_df["Matriculados_pred"].sum()
    ing = pred_df["Ingreso_estimado"].sum()

    ws.merge_cells("A1:K1")
    sc(ws, 1, 1, f"PREDICCIONES — {tipo_lbl} | 2026-II Inicio_2",
       fnt=Font(name="Arial", bold=True, color="FFFFFF", size=12),
       aln=xal(), fil=xfill(color_hdr))
    ws.row_dimensions[1].height = 22
    ws.merge_cells("A2:K2")
    sc(ws, 2, 1, f"Modelo: {mejor} | Total: {tot:,} alumnos | Ingreso: S/. {ing:,.0f}",
       fnt=xfn(9, i=True, c="595959"), aln=xal(), fil=xfill(C["GRAY"]))

    hdrs = ["N°", "Programa Limpio", "Naturaleza", "Convocatoria", "Inicio",
            "Matriculados Pred.", "Precio Prom. (S/.)", "Ingreso Est. (S/.)",
            "Nº Lanzamientos", "Confianza", "Método"]
    for c, h in enumerate(hdrs, 1):
        sc(ws, 3, c, h, fnt=xfw(9), aln=xal("center", "center", True),
           fil=xfill(color_hdr), brd=BT)
    ws.row_dimensions[3].height = 28

    for i, row in pred_df.iterrows():
        r  = 4 + i
        ff = xfill(C["PRED"]) if i % 2 == 0 else xfill(C["PRED2"])
        sc(ws, r, 1, i + 1,                    fnt=xfn(9), aln=xal(), fil=ff, brd=BT)
        sc(ws, r, 2, str(row["prog_std"]),      fnt=xfn(9), aln=xal("left", w=True), fil=ff, brd=BT)
        sc(ws, r, 3, row["Naturaleza"],         fnt=xfn(9), aln=xal(), fil=ff, brd=BT)
        sc(ws, r, 4, row["Convocatoria"],       fnt=xfn(9), aln=xal(), fil=ff, brd=BT)
        sc(ws, r, 5, row["Inicio"],             fnt=xfn(9), aln=xal(), fil=ff, brd=BT)
        sc(ws, r, 6, row["Matriculados_pred"],  fnt=xfn(9, b=True), aln=xal(), fil=ff, brd=BT, fmt="#,##0")
        sc(ws, r, 7, int(round(row["Precio_medio"])), fnt=xfn(9), aln=xal(), fil=ff, brd=BT, fmt="#,##0")
        sc(ws, r, 8, row["Ingreso_estimado"],   fnt=xfn(9, b=True), aln=xal(), fil=ff, brd=BT, fmt="#,##0")
        sc(ws, r, 9, row["N_lanzamientos"],     fnt=xfn(9), aln=xal(), fil=ff, brd=BT)
        sc(ws, r, 10, row["Confianza"],         fnt=xfn(9, b=True), aln=xal(), fil=conf_fill(row["Confianza"]), brd=BT)
        sc(ws, r, 11, row["Metodo"],            fnt=xfn(9, i=True, c="595959"), aln=xal(), fil=ff, brd=BT)
        ws.row_dimensions[r].height = 15

    rt = 4 + len(pred_df)
    ws.merge_cells(f"A{rt}:E{rt}")
    sc(ws, rt, 1, "TOTAL", fnt=xfw(11), aln=xal(), fil=xfill(color_hdr), brd=BM)
    sc(ws, rt, 6, tot,     fnt=xfw(11), aln=xal(), fil=xfill(color_hdr), brd=BM, fmt="#,##0")
    sc(ws, rt, 8, ing,     fnt=xfw(11), aln=xal(), fil=xfill(color_hdr), brd=BM, fmt="#,##0")
    ws.row_dimensions[rt].height = 20

    for col, w in zip(range(1, 12), [5, 80, 14, 14, 12, 15, 16, 18, 14, 11, 20]):
        ws.column_dimensions[get_column_letter(col)].width = w
    return ws


def _hoja_pred_2026iii(wb, sheet_name, data_i1, data_i2, tipo_lbl, color_hdr):
    """Hoja de predicciones 2026-III con Inicio_1 e Inicio_2."""
    ws   = wb.create_sheet(sheet_name)
    ti1m = data_i1["Matriculados_pred"].sum(); ti1i = data_i1["Ingreso_estimado"].sum()
    ti2m = data_i2["Matriculados_pred"].sum(); ti2i = data_i2["Ingreso_estimado"].sum()

    for r, txt, col in [
        (1, f"PREDICCIONES — {tipo_lbl} | 2026-III · Inicio_1 e Inicio_2", color_hdr),
        (2, f"Inicio_1 — Matriculados: {ti1m:,}  |  Ingreso: S/. {ti1i:,.0f}", C["I1"]),
        (3, f"Inicio_2 — Matriculados: {ti2m:,}  |  Ingreso: S/. {ti2i:,.0f}", C["I2"]),
        (4, f"TOTAL — Matriculados: {ti1m+ti2m:,}  |  Ingreso: S/. {ti1i+ti2i:,.0f}", C["DARK"]),
    ]:
        ws.merge_cells(f"A{r}:J{r}")
        sc(ws, r, 1, txt,
           fnt=Font(name="Arial", bold=True, color="FFFFFF", size=11 if r == 1 else 10),
           aln=xal("left"), fil=xfill(col))
        ws.row_dimensions[r].height = 20 if r == 1 else 18

    hdrs = ["N°", "Programa Limpio", "Naturaleza", "Matriculados Pred.",
            "Precio Prom. (S/.)", "Ingreso Est. (S/.)", "N° Lanzamientos",
            "Confianza", "Estrato", "Data Fuente"]
    fila = 6
    for bloque, data, col_sep, f1, f2 in [
        ("INICIO_1", data_i1, C["I1"], "D6EAF8", "AED6F1"),
        ("INICIO_2", data_i2, C["I2"], "D5F5E3", "A9DFBF"),
    ]:
        ws.merge_cells(f"A{fila}:J{fila}")
        sc(ws, fila, 1, f"▌  {bloque}  —  2026-III",
           fnt=Font(name="Arial", bold=True, color="FFFFFF", size=11),
           aln=xal("left"), fil=xfill(col_sep))
        ws.row_dimensions[fila].height = 20
        fila += 1
        for c, h in enumerate(hdrs, 1):
            sc(ws, fila, c, h, fnt=xfw(9), aln=xal("center", "center", True),
               fil=xfill(col_sep), brd=BT)
        ws.row_dimensions[fila].height = 26
        fila += 1
        for i, row in data.iterrows():
            ff = xfill(f1) if i % 2 == 0 else xfill(f2)
            sc(ws, fila, 1, i + 1,                    fnt=xfn(9), aln=xal(), fil=ff, brd=BT)
            sc(ws, fila, 2, str(row["prog_std"]),      fnt=xfn(9), aln=xal("left", w=True), fil=ff, brd=BT)
            sc(ws, fila, 3, row["Naturaleza"],         fnt=xfn(9), aln=xal(), fil=ff, brd=BT)
            sc(ws, fila, 4, row["Matriculados_pred"],  fnt=xfn(9, b=True), aln=xal(), fil=ff, brd=BT, fmt="#,##0")
            sc(ws, fila, 5, int(round(row["Precio_medio"])), fnt=xfn(9), aln=xal(), fil=ff, brd=BT, fmt="#,##0")
            sc(ws, fila, 6, row["Ingreso_estimado"],   fnt=xfn(9, b=True), aln=xal(), fil=ff, brd=BT, fmt="#,##0")
            sc(ws, fila, 7, row["N_lanzamientos"],     fnt=xfn(9), aln=xal(), fil=ff, brd=BT)
            sc(ws, fila, 8, row["Confianza"],          fnt=xfn(9, b=True), aln=xal(), fil=conf_fill(row["Confianza"]), brd=BT)
            estrato = row.get("Estrato", "")
            sc(ws, fila, 9, estrato,                   fnt=xfn(9, i=True), aln=xal(), fil=ff, brd=BT)
            sc(ws, fila, 10, str(row["Data_fuente"]),  fnt=xfn(8, i=True, c="595959"), aln=xal("left", w=True), fil=ff, brd=BT)
            ws.row_dimensions[fila].height = 15
            fila += 1
        ws.merge_cells(f"A{fila}:C{fila}")
        sc(ws, fila, 1, f"SUBTOTAL {bloque}", fnt=xfw(10), aln=xal(), fil=xfill(col_sep), brd=BM)
        sc(ws, fila, 4, data["Matriculados_pred"].sum(), fnt=xfw(10), aln=xal(), fil=xfill(col_sep), brd=BM, fmt="#,##0")
        sc(ws, fila, 6, data["Ingreso_estimado"].sum(),  fnt=xfw(10), aln=xal(), fil=xfill(col_sep), brd=BM, fmt="#,##0")
        ws.row_dimensions[fila].height = 18
        fila += 3

    fila -= 2
    ws.merge_cells(f"A{fila}:C{fila}")
    sc(ws, fila, 1, "TOTAL 2026-III", fnt=xfw(11), aln=xal(), fil=xfill(C["DARK"]), brd=BM)
    sc(ws, fila, 4, ti1m + ti2m, fnt=xfw(11), aln=xal(), fil=xfill(C["DARK"]), brd=BM, fmt="#,##0")
    sc(ws, fila, 6, ti1i + ti2i, fnt=xfw(11), aln=xal(), fil=xfill(C["DARK"]), brd=BM, fmt="#,##0")
    ws.row_dimensions[fila].height = 20

    for col, w in zip(range(1, 11), [5, 80, 14, 16, 16, 18, 14, 11, 12, 120]):
        ws.column_dimensions[get_column_letter(col)].width = w
    return ws


def _hoja_sustento(wb, sheet_name, df_tr, tipo_lbl, color_hdr):
    """Sustento histórico: única hoja con Programa | Programa Limpio."""
    ws = wb.create_sheet(sheet_name)
    ws.merge_cells("A1:H1")
    sc(ws, 1, 1, f"SUSTENTO HISTÓRICO — {tipo_lbl} | En qué convocatorias se basa cada predicción",
       fnt=Font(name="Arial", bold=True, color="FFFFFF", size=12),
       aln=xal(), fil=xfill(color_hdr))
    ws.row_dimensions[1].height = 22
    ws.merge_cells("A2:H2")
    sc(ws, 2, 1, 'Programa = nombre canónico · Programa Limpio = clave sin stopwords · "no" conservado',
       fnt=xfn(9, i=True, c="595959"), aln=xal("left"), fil=xfill(C["GRAY"]))
    ws.row_dimensions[2].height = 16

    hdrs = ["Programa", "Programa Limpio", "Naturaleza", "Convocatoria",
            "Inicio (N°)", "Mat. Real", "Pred. Modelo", "Data Fuente (historial usado)"]
    for c, h in enumerate(hdrs, 1):
        sc(ws, 3, c, h, fnt=xfw(9), aln=xal("center", "center", True),
           fil=xfill(color_hdr), brd=BT)
    ws.row_dimensions[3].height = 24

    nat_actual = None
    fila = 4
    for i, row in df_tr.sort_values(["Naturaleza", "Programa", "Convocatoria", "inicio_num"]).iterrows():
        nat = str(row.get("Naturaleza", ""))
        if nat != nat_actual:
            ws.merge_cells(f"A{fila}:H{fila}")
            col_sep = color_hdr if nat == "Empresarial" else C["ORG"]
            sc(ws, fila, 1, f"▌ {nat.upper()}",
               fnt=Font(name="Arial", bold=True, color="FFFFFF", size=10),
               aln=xal("left"), fil=xfill(col_sep))
            ws.row_dimensions[fila].height = 18
            fila += 1
            nat_actual = nat
        ep  = row.get("Error_pct")
        ep  = float(ep) if ep is not None and not pd.isna(ep) else None
        ff  = xfill(C["GRAY"]) if i % 2 == 0 else None
        pl  = str(row.get("Programa Limpio", row.get("prog_std", "")))
        sc(ws, fila, 1, str(row.get("Programa", "")),     fnt=xfn(9), aln=xal("left", w=True), fil=ff, brd=BT)
        sc(ws, fila, 2, pl,                               fnt=xfn(9, i=True, c="595959"), aln=xal("left", w=True), fil=ff, brd=BT)
        sc(ws, fila, 3, nat, fnt=xfn(9, b=True, c="7030A0" if nat == "Sectorial" else "2E75B6"), aln=xal(), fil=ff, brd=BT)
        sc(ws, fila, 4, row.get("Convocatoria", ""),      fnt=xfn(9), aln=xal(), fil=ff, brd=BT)
        sc(ws, fila, 5, row.get("inicio_num", ""),        fnt=xfn(9), aln=xal(), fil=ff, brd=BT)
        sc(ws, fila, 6, row.get("Matriculados", ""),      fnt=xfn(9), aln=xal(), fil=ff, brd=BT, fmt="#,##0")
        sc(ws, fila, 7, row.get("Pred_hist", ""),         fnt=xfn(9, b=True), aln=xal(), fil=sem(ep) if ep else ff, brd=BT, fmt="#,##0")
        sc(ws, fila, 8, str(row.get("data_fuente", "")),  fnt=xfn(8, i=True, c="595959"), aln=xal("left", w=True), fil=ff, brd=BT)
        ws.row_dimensions[fila].height = 15
        fila += 1

    fila += 1
    for c, t, col in [(1, "Leyenda:", C["GRAY"]), (2, "≤15% Bueno", C["GREEN"]),
                      (3, "15-30% Regular", C["YELL"]), (4, ">30% Alto", C["RED"])]:
        sc(ws, fila, c, t, fnt=xfn(9, b=(c == 1)), aln=xal(), fil=xfill(col), brd=BT)

    for col, w in zip(range(1, 9), [80, 60, 14, 14, 10, 12, 12, 120]):
        ws.column_dimensions[get_column_letter(col)].width = w
    return ws


# ── API pública ───────────────────────────────────────────────

def exportar_excel(state, output_path: Path, hojas: list):
    """
    Construye y guarda el Excel final con las hojas seleccionadas.
    Valida la integridad del archivo al final.
    """
    r   = state.results
    wb  = Workbook()

    # Eliminar hoja vacía por defecto
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    hoja_map = {
        "Métricas CU (Cursos)":       lambda: _hoja_metricas(wb, "Métricas CU (Cursos)",   r.df_results_cu, r.cv_cu, r.mejor_cu, "CU (Cursos)",   C["BLUE"]),
        "Métricas C5 (Diplomas)":     lambda: _hoja_metricas(wb, "Métricas C5 (Diplomas)", r.df_results_c5, r.cv_c5, r.mejor_c5, "C5 (Diplomas)", C["PRPL"]),
        "Predicciones CU 2026-II":    lambda: _hoja_predicciones(wb, "Predicciones CU 2026-II", r.pred_cu_26ii, "CU (Cursos)",   r.mejor_cu, C["DARK"]),
        "Predicciones C5 2026-II":    lambda: _hoja_predicciones(wb, "Predicciones C5 2026-II", r.pred_c5_26ii, "C5 (Diplomas)", r.mejor_c5, C["PRPL"]),
        "Resumen Ejecutivo":          lambda: _hoja_resumen(wb, r),
        "Sustento Histórico CU":      lambda: _hoja_sustento(wb, "Sustento Histórico CU", r.df_tr_cu, "CU (Cursos)",   C["BLUE"]),
        "Sustento Histórico C5":      lambda: _hoja_sustento(wb, "Sustento Histórico C5", r.df_tr_c5, "C5 (Diplomas)", C["PRPL"]),
        "Pred CU 2026-III":           lambda: _hoja_pred_2026iii(wb, "Pred CU 2026-III", r.pred_cu_26iii_i1, r.pred_cu_26iii_i2, "CU (Cursos)",   C["DARK"]),
        "Pred C5 2026-III":           lambda: _hoja_pred_2026iii(wb, "Pred C5 2026-III", r.pred_c5_26iii_i1, r.pred_c5_26iii_i2, "C5 (Diplomas)", C["PRPL"]),
    }

    for nombre_hoja in hojas:
        if nombre_hoja in hoja_map:
            log.info(f"Escribiendo hoja: {nombre_hoja}")
            hoja_map[nombre_hoja]()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)

    # Verificación de integridad
    size = output_path.stat().st_size
    if size < MIN_SIZE_EXCEL_BYTES:
        raise RuntimeError(
            f"El Excel generado ({size} bytes) es menor al mínimo esperado "
            f"({MIN_SIZE_EXCEL_BYTES} bytes). Posible archivo corrupto."
        )
    log.info(f"Excel guardado: {output_path} ({size:,} bytes)")


def _hoja_resumen(wb, r):
    """Resumen ejecutivo con KPIs de todas las predicciones."""
    ws = wb.create_sheet("Resumen Ejecutivo")
    ws.merge_cells("A1:H1")
    sc(ws, 1, 1, "RESUMEN EJECUTIVO — MODELO PREDICTIVO PEE",
       fnt=Font(name="Arial", bold=True, color="FFFFFF", size=13),
       aln=xal(), fil=xfill(C["DARK"]))
    ws.row_dimensions[1].height = 26

    ws.merge_cells("A3:H3")
    sc(ws, 3, 1, "PREDICCIÓN: 2026-II Inicio_2",
       fnt=xfw(11), aln=xal(), fil=xfill(C["BLUE"]))
    ws.row_dimensions[3].height = 20

    kpis = [
        ("CU — Matriculados pred.",   f"{r.pred_cu_26ii['Matriculados_pred'].sum():,}",    C["BLUE"]),
        ("CU — Ingreso estimado",     f"S/. {r.pred_cu_26ii['Ingreso_estimado'].sum():,.0f}", C["BLUE"]),
        ("C5 — Matriculados pred.",   f"{r.pred_c5_26ii['Matriculados_pred'].sum():,}",    C["PRPL"]),
        ("C5 — Ingreso estimado",     f"S/. {r.pred_c5_26ii['Ingreso_estimado'].sum():,.0f}", C["PRPL"]),
        ("TOTAL — Matriculados",      f"{r.pred_cu_26ii['Matriculados_pred'].sum()+r.pred_c5_26ii['Matriculados_pred'].sum():,}", C["DARK"]),
        ("TOTAL — Ingreso",           f"S/. {r.pred_cu_26ii['Ingreso_estimado'].sum()+r.pred_c5_26ii['Ingreso_estimado'].sum():,.0f}", C["DARK"]),
    ]
    for i, (lbl, val, col) in enumerate(kpis):
        rr = 5 + i * 2
        ws.merge_cells(f"B{rr}:D{rr}")
        ws.merge_cells(f"E{rr}:G{rr}")
        sc(ws, rr, 2, lbl, fnt=xfw(10), aln=xal(), fil=xfill(col), brd=BM)
        sc(ws, rr, 5, val, fnt=Font(name="Arial", bold=True, color=col, size=14),
           aln=xal(), fil=xfill(C["PRED"]), brd=BM)
        ws.row_dimensions[rr].height = 22

    for col, w in zip(range(1, 9), [18, 20, 12, 12, 12, 12, 14, 16]):
        ws.column_dimensions[get_column_letter(col)].width = w
    return ws
