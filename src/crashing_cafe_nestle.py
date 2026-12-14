# -*- coding: utf-8 -*-
"""
Proyecto de Matemáticas Discretas / Investigación de Operaciones
Planeación y Optimización de la Cadena de Valor del Café (Nestlé - Productores)
Modelo: Grafo Dirigido Acíclico (DAG) + CPM + Crashing por Programación Entera Mixta (MILP)
Nombre del alumno: Gonzalez Rangel Carlos Alejandro.
Docente: Rodriguez Diaz Antonio.
"""

import json
import numpy as np
import networkx as nx
from scipy.optimize import milp, LinearConstraint, Bounds

# 1. DATOS DE ENTRADA: Nodo -> (Actividad, Predecesoras, Tn, Tq, Costo_Normal_$k, Costo_Quiebre_$k)
ACT = {
    "A": ("Diagnóstico de finca y contrato marco con Nestlé", [], 2, 1, 45, 75),
    "B": ("Análisis de suelo, agua y trazabilidad GPS", ["A"], 3, 2, 60, 95),
    "C": ("Gestión de microcréditos y financiamiento agrícola", ["A"], 4, 2, 50, 80),
    "D": ("Certificación de estándares 4C / Rainforest Alliance", ["B"], 7, 4, 180, 300),
    "E": ("Compra consolidada de biofertilizantes e insumos", ["C"], 4, 2, 140, 210),
    "F": ("Rehabilitación de cafetales y manejo de sombra", ["D"], 6, 4, 260, 380),
    "G": ("Instalación de módulos ecológicos de beneficio húmedo", ["D"], 7, 4, 320, 470),
    "H": ("Capacitación en agricultura regenerativa y poda", ["D"], 5, 3, 90, 140),
    "I": ("Control preventivo de roya y broca del café", ["C", "E"], 6, 4, 190, 270),
    "J": ("Cosecha selectiva de cereza madura (pizca)", ["F", "G"], 5, 3, 350, 510),
    "K": ("Sistema digital de trazabilidad y registro de lotes", ["H"], 3, 2, 75, 115),
    "L": ("Pre-muestreo de calidad en taza (catación Q-Grader)", ["H", "I"], 2, 1, 55, 85),
    "M": ("Despulpado, fermentación controlada y lavado", ["J"], 4, 2, 160, 250),
    "N": ("Secado mecánico / patios solares y trillado", ["M"], 5, 3, 210, 330),
    "O": ("Auditoría final de sustentabilidad y cero deforestación", ["K", "L"], 3, 2, 85, 130),
    "P": ("Ensacado, etiquetado QR y consolidación en cooperativa", ["N"], 3, 2, 110, 165),
    "Q": ("Flete y logística hacia planta procesadora Nestlé", ["O", "P"], 3, 2, 175, 250),
    "R": ("Recepción, liquidación con prima de sustentabilidad y cierre", ["Q"], 1, 1, 40, 40),
}

NODES = list(ACT.keys())
IDX = {n: i for i, n in enumerate(NODES)}
N = len(NODES)

tn = {n: ACT[n][2] for n in NODES}
tq = {n: ACT[n][3] for n in NODES}
cn = {n: ACT[n][4] for n in NODES}
cq = {n: ACT[n][5] for n in NODES}
maxr = {n: tn[n] - tq[n] for n in NODES}
slope = {n: (cq[n] - cn[n]) / maxr[n] if maxr[n] > 0 else 0.0 for n in NODES}
preds = {n: ACT[n][1] for n in NODES}

# 2. CONSTRUCCIÓN Y VALIDACIÓN DEL GRAFO DIRIGIDO ACÍCLICO (DAG)
G = nx.DiGraph()
G.add_nodes_from(NODES)
for n in NODES:
    for p in preds[n]:
        G.add_edge(p, n)
assert nx.is_directed_acyclic_graph(G), "Error: La red contiene un ciclo."

# 3. ALGORITMO CPM (FORWARD & BACKWARD PASS)
def cpm(dur):
    topo = list(nx.topological_sort(G))
    ES, EF = {}, {}
    for n in topo:
        ES[n] = max([EF[p] for p in preds[n]], default=0)
        EF[n] = ES[n] + dur[n]
    T = max(EF.values())
    LF, LS = {}, {}
    for n in reversed(topo):
        succ = list(G.successors(n))
        LF[n] = min([LS[s] for s in succ], default=T)
        LS[n] = LF[n] - dur[n]
    slack = {n: LS[n] - ES[n] for n in NODES}
    crit = [n for n in topo if slack[n] == 0]
    return ES, EF, LS, LF, slack, crit, T

# 4. OPTIMIZACIÓN DE CRASHING (PROGRAMACIÓN LINEAL ENTERA MIXTA - HiGHS)
def crash(T_meta):
    nv = 2 * N  # [y_0..y_17 (enteras), s_0..s_17 (continuas)]
    c = np.zeros(nv)
    for n in NODES:
        c[IDX[n]] = slope[n]

    rows, lb, ub = [], [], []
    for j in NODES:
        for i in preds[j]:
            r = np.zeros(nv)
            r[N + IDX[j]] = 1    # s_j
            r[N + IDX[i]] = -1   # -s_i
            r[IDX[i]] = 1        # +y_i
            rows.append(r)
            lb.append(tn[i])     # s_j - s_i + y_i >= tn_i
            ub.append(np.inf)

    # Restricción de tiempo máximo de entrega (Nodo R)
    r = np.zeros(nv)
    r[N + IDX["R"]] = 1
    r[IDX["R"]] = -1
    rows.append(r)
    lb.append(-np.inf)
    ub.append(T_meta - tn["R"])

    integrality = np.array([1] * N + [0] * N)
    lo = np.zeros(nv)
    hi = np.array([maxr[n] for n in NODES] + [np.inf] * N, dtype=float)

    res = milp(
        c,
        constraints=LinearConstraint(np.array(rows), lb, ub),
        integrality=integrality,
        bounds=Bounds(lo, hi)
    )
    if not res.success:
        return None
    y = {n: int(round(res.x[IDX[n]])) for n in NODES}
    return y, float(res.fun)

def evaluate(y):
    dur = {n: tn[n] - y[n] for n in NODES}
    cost = sum(cn.values()) + sum(slope[n] * y[n] for n in NODES)
    return dur, cost

if __name__ == "__main__":
    base_cost = sum(cn.values())
    ES0, EF0, LS0, LF0, SL0, CR0, T0 = cpm(tn)
    print(f"Costo base: ${base_cost}k MXN | Duración normal: {T0} semanas")
    print("Ruta crítica normal:", " -> ".join(CR0))

    T_META = 28
    BUDGET = 3250
    y, extra = crash(T_META)
    dur1, cost1 = evaluate(y)
    ES1, EF1, LS1, LF1, SL1, CR1, T1 = cpm(dur1)

    print(f"\nMeta {T_META} sem -> Costo extra: ${extra:.0f}k | Costo total: ${cost1:.0f}k | T={T1}")
    print("Actividades aceleradas:", {k: v for k, v in y.items() if v > 0})
    print("Ruta crítica optimizada:", " -> ".join(CR1))

    # Generación de curva Tiempo-Costo
    curve = []
    for T in range(T0, 0, -1):
        out = crash(T)
        if out is None:
            break
        yy, ex = out
        curve.append({
            "T": T, "extra": ex, "total": base_cost + ex,
            "y": {k: v for k, v in yy.items() if v > 0}
        })

    out_data = {
        "base_cost": base_cost, "T0": T0, "crit0": CR0,
        "ES0": ES0, "EF0": EF0, "SL0": SL0,
        "T_meta": T_META, "budget": BUDGET,
        "y": y, "extra": extra, "cost1": cost1, "T1": T1, "crit1": CR1,
        "ES1": ES1, "EF1": EF1, "SL1": SL1, "dur1": dur1,
        "curve": curve, "T_min": curve[-1]["T"],
        "slope": slope, "maxr": maxr
    }
    with open("resultados_cafe.json", "w", encoding="utf-8") as f:
        json.dump(out_data, f, indent=2, ensure_ascii=False)
