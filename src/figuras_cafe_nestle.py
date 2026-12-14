# -*- coding: utf-8 -*-
import os
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
import crashing_cafe_nestle as M

os.makedirs("fig_cafe", exist_ok=True)
with open("resultados_cafe.json", encoding="utf-8") as f:
    R = json.load(f)

pos = {
    "A": (0.0, 2.2), "B": (1.1, 3.2), "C": (1.1, 0.8),
    "D": (2.2, 3.2), "E": (2.2, 0.8), "F": (3.4, 4.3),
    "G": (3.4, 3.1), "H": (3.4, 1.9), "I": (3.4, 0.7),
    "J": (4.6, 3.7), "K": (4.6, 1.9), "L": (4.6, 0.7),
    "M": (5.7, 3.7), "O": (5.7, 1.3), "N": (6.8, 3.7),
    "P": (7.9, 3.7), "Q": (8.9, 2.4), "R": (10.0, 2.4)
}

def draw_net(dur, crit, y_red, title, fn):
    fig, ax = plt.subplots(figsize=(12, 5.2))
    for u, v in M.G.edges():
        iscrit = (u in crit) and (v in crit)
        ax.add_patch(FancyArrowPatch(
            pos[u], pos[v], arrowstyle="-|>", mutation_scale=13,
            shrinkA=18, shrinkB=18, color="#922B21" if iscrit else "#AEB6BF",
            lw=2.3 if iscrit else 1.1, zorder=1
        ))
    for n, (x, yy) in pos.items():
        c = n in crit
        ax.scatter(x, yy, s=960, color="#FADBD8" if c else "#EBF5FB",
                   edgecolor="#922B21" if c else "#2874A6", lw=2.1, zorder=2)
        ax.text(x, yy + 0.04, n, ha="center", va="center", fontsize=11, fontweight="bold", zorder=3)
        lab = f"{dur[n]} sem" + (f" (-{y_red[n]})" if y_red.get(n) else "")
        ax.text(x, yy - 0.44, lab, ha="center", va="center", fontsize=7.8,
                color="#922B21" if y_red.get(n) else "#1B4F72", zorder=3)
    ax.set_title(title, fontsize=12.5, fontweight="bold")
    ax.axis("off"); ax.set_xlim(-0.6, 10.6); ax.set_ylim(0.0, 5.0)
    fig.tight_layout(); fig.savefig(fn, dpi=220); plt.close(fig)

draw_net(M.tn, R["crit0"], {n: 0 for n in M.NODES}, "Red de Actividades - Plan Normal (40 sem)", "fig_cafe/red_normal.png")
draw_net(R["dur1"], R["crit1"], R["y"], "Red de Actividades - Plan Optimizado (28 sem)", "fig_cafe/red_optima.png")

# Curva Tiempo-Costo
T_vals = [p["T"] for p in R["curve"]]
C_vals = [p["total"] for p in R["curve"]]
fig, ax = plt.subplots(figsize=(8.6, 4.6))
ax.plot(T_vals, C_vals, marker="o", color="#1E4D2B", lw=2.3)
ax.axhline(R["budget"], color="#A93226", ls="--", label=f"Presupuesto máximo (${R['budget']:,}k MXN)")
i_m = T_vals.index(R["T_meta"])
ax.scatter([R["T_meta"]], [C_vals[i_m]], s=170, color="#D4AC0D", zorder=5, label=f"Meta: {R['T_meta']} sem (${C_vals[i_m]:,}k)")
ax.invert_xaxis(); ax.set_xlabel("Duración (semanas)"); ax.set_ylabel("Costo total ($k MXN)")
ax.set_title("Curva Tiempo-Costo: Cadena de Valor del Café", fontweight="bold")
ax.grid(alpha=0.35, linestyle=":"); ax.legend()
fig.tight_layout(); fig.savefig("fig_cafe/curva.png", dpi=220); plt.close(fig)

# Barras de asignación de inversión
ns = [n for n in M.NODES if R["y"][n] > 0]
fig, ax = plt.subplots(figsize=(8.2, 4.2))
bars = ax.bar(ns, [R["y"][n] * M.slope[n] for n in ns], color="#2E6B3E", edgecolor="#1E4D2B", width=0.55)
for r, n in zip(bars, ns):
    ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 4,
            f"-{R['y'][n]} sem\n(${R['y'][n]*M.slope[n]:.0f}k)", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
ax.set_ylim(0, max([R["y"][n] * M.slope[n] for n in ns]) * 1.28)
ax.set_ylabel("Inversión adicional ($k MXN)"); ax.set_xlabel("Actividad acelerada")
ax.set_title("Asignación Óptima de Capital de Aceleración", fontweight="bold")
ax.grid(axis="y", alpha=0.35, linestyle=":")
fig.tight_layout(); fig.savefig("fig_cafe/reducciones.png", dpi=220); plt.close(fig)

# Gantt comparativo
fig, axs = plt.subplots(1, 2, figsize=(12.5, 5.6), sharey=True)
for ax, (ES_v, dur_v, crit_v, t_str) in zip(axs, [
    (R["ES0"], M.tn, R["crit0"], f"Plan Normal: {R['T0']} semanas"),
    (R["ES1"], R["dur1"], R["crit1"], f"Plan Optimizado: {R['T1']} semanas")
]):
    for k, n in enumerate(M.NODES):
        ax.barh(k, dur_v[n], left=ES_v[n], color="#A93226" if n in crit_v else "#5499C7", edgecolor="white", height=0.72)
    ax.set_yticks(range(len(M.NODES))); ax.set_yticklabels(M.NODES, fontweight="bold")
    ax.invert_yaxis(); ax.set_xlim(0, R["T0"] + 2); ax.set_title(t_str, fontweight="bold")
    ax.set_xlabel("Semanas"); ax.grid(axis="x", alpha=0.35, linestyle=":")
fig.tight_layout(); fig.savefig("fig_cafe/gantt.png", dpi=220); plt.close(fig)
print("Figuras generadas en fig_cafe/")
