#!/usr/bin/env python3
"""
orbit/plots.py - gera PNGs dos graficos (matplotlib, Agg) para Telegram/PDF.
Somente leitura. Degrada silenciosamente se matplotlib faltar.
"""
import os
import sys
import math
import time
from datetime import datetime, timezone, timedelta

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    HAS_MPL = True
except Exception as e:
    HAS_MPL = False
    MPL_ERR = str(e)

try:
    from zoneinfo import ZoneInfo
    SP = ZoneInfo("America/Sao_Paulo")
except Exception:
    SP = timezone(timedelta(hours=-3))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import dashboard as DASH
except Exception:
    DASH = None

PALETA = {
    "fg": "#e6edf3",
    "bg": "#0a0e14",
    "grid": "#30363d",
    "accent": "#58a6ff",
    "ok": "#3fb950",
    "warn": "#d29922",
    "danger": "#f85149",
    "muted": "#8b949e",
}


def _setup_dark():
    plt.rcParams.update({
        "figure.facecolor": PALETA["bg"],
        "axes.facecolor": PALETA["bg"],
        "axes.edgecolor": PALETA["grid"],
        "axes.labelcolor": PALETA["fg"],
        "xtick.color": PALETA["muted"],
        "ytick.color": PALETA["muted"],
        "text.color": PALETA["fg"],
        "grid.color": PALETA["grid"],
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
    })


def plot_h1(series, goal, p0, outpath):
    if not HAS_MPL or not series:
        return False
    _setup_dark()
    fig, ax1 = plt.subplots(figsize=(9, 4.5), dpi=110)
    n_vals = [n for n, _ in series]
    rates = [(h / n) * 100 for n, h in series]
    pvals = []
    for n, h in series:
        # -log10 p (aprox unilateral)
        if n <= 0:
            pvals.append(0)
            continue
        try:
            pv = sum(
                math.comb(n, k) * (p0 ** k) * ((1 - p0) ** (n - k))
                for k in range(h, n + 1)
            )
        except Exception:
            pv = 1.0
        pvals.append(-math.log10(max(pv, 1e-8)))

    ax1.plot(n_vals, rates, "o-", color=PALETA["accent"], label="taxa acumulada (%)", lw=2)
    ax1.axhline(p0 * 100, color=PALETA["muted"], ls="--", lw=1, label=f"acaso {p0 * 100:.0f}%")
    ax1.axvline(goal, color=PALETA["warn"], ls="--", lw=1, label=f"meta n={goal}")
    ax1.set_xlabel("n (amostra)")
    ax1.set_ylabel("taxa de acerto (%)", color=PALETA["accent"])
    ax1.tick_params(axis="y", labelcolor=PALETA["accent"])
    ax1.grid(True, alpha=0.3)
    ax1.set_title("H1 (gap_v1, G1, k=3) - progresso")

    ax2 = ax1.twinx()
    ax2.plot(n_vals, pvals, "s--", color=PALETA["danger"], label="-log10(p)", lw=1.5, alpha=0.85)
    ax2.axhline(-math.log10(0.05), color=PALETA["danger"], ls=":", lw=1, alpha=0.6)
    ax2.set_ylabel("-log10(p)", color=PALETA["danger"])
    ax2.tick_params(axis="y", labelcolor=PALETA["danger"])

    lines = ax1.get_legend_handles_labels()[0] + ax2.get_legend_handles_labels()[0]
    labels = ax1.get_legend_handles_labels()[1] + ax2.get_legend_handles_labels()[1]
    ax1.legend(lines, labels, loc="upper left", facecolor=PALETA["bg"],
               edgecolor=PALETA["grid"], labelcolor=PALETA["fg"], fontsize=8)

    fig.tight_layout()
    fig.savefig(outpath, facecolor=PALETA["bg"])
    plt.close(fig)
    return True


def plot_strategies(strats, outpath):
    if not HAS_MPL or not strats:
        return False
    _setup_dark()
    strats = sorted(strats, key=lambda s: -s["rate"])[:12]
    labels = [f'{s["predictor"]}/{s["target"]}' for s in strats]
    rates = [s["rate"] * 100 for s in strats]
    p0s = [s["p0"] * 100 for s in strats]

    fig, ax = plt.subplots(figsize=(9, max(3.5, 0.45 * len(strats) + 1.5)), dpi=110)
    y = list(range(len(labels)))[::-1]
    ax.barh(y, rates, color=PALETA["accent"], label="ao vivo", height=0.6)
    ax.barh(y, p0s, color=PALETA["muted"], alpha=0.35, label="acaso", height=0.9)
    for i, s in enumerate(strats):
        yy = y[i]
        ax.text(rates[i] + 0.3, yy, f'{rates[i]:.1f}% (n={s["n"]})',
                va="center", fontsize=8, color=PALETA["fg"])
        if s["tag"] == "ok":
            ax.text(-0.2, yy, "★", va="center", ha="right", fontsize=12, color=PALETA["ok"])

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8)
    ax.set_xlabel("taxa de acerto (%)")
    ax.set_title("Estrategias ao vivo x acaso  (★ = p ajustado < 0.05)")
    ax.grid(True, axis="x", alpha=0.3)
    ax.legend(loc="lower right", facecolor=PALETA["bg"], edgecolor=PALETA["grid"],
              labelcolor=PALETA["fg"], fontsize=8)
    fig.tight_layout()
    fig.savefig(outpath, facecolor=PALETA["bg"])
    plt.close(fig)
    return True


def plot_heatmap(hourly, outpath):
    if not HAS_MPL or not hourly:
        return False
    _setup_dark()
    dates = sorted(set(d for d, _ in hourly))[-14:]
    hours = sorted(set(h for _, h in hourly))
    if not dates or not hours:
        return False

    M = [[hourly.get((d, h), 0) for h in hours] for d in dates]
    fig, ax = plt.subplots(figsize=(max(6, 0.55 * len(hours) + 2), max(3.5, 0.4 * len(dates) + 1.5)), dpi=110)
    im = ax.imshow(M, aspect="auto", cmap="Blues", vmin=0, vmax=5)
    ax.set_xticks(range(len(hours)))
    ax.set_xticklabels(hours, fontsize=8)
    ax.set_yticks(range(len(dates)))
    ax.set_yticklabels([d[5:] if len(d) > 5 else d for d in dates], fontsize=8)
    ax.set_title("Cobertura: posicoes coletadas por hora x dia")
    for i in range(len(dates)):
        for j in range(len(hours)):
            v = M[i][j]
            if v:
                ax.text(j, i, str(v), ha="center", va="center",
                        fontsize=7, color="white" if v >= 3 else PALETA["fg"])
    fig.tight_layout()
    fig.savefig(outpath, facecolor=PALETA["bg"])
    plt.close(fig)
    return True


def plot_draws_per_day(series, outpath):
    if not HAS_MPL or not series:
        return False
    _setup_dark()
    series = series[-30:]
    dates = [d for d, _ in series]
    vals = [v for _, v in series]
    fig, ax = plt.subplots(figsize=(9, 3.5), dpi=110)
    ax.bar(range(len(dates)), vals, color=PALETA["accent"], width=0.75)
    step = max(1, len(dates) // 8)
    ax.set_xticks(range(0, len(dates), step))
    ax.set_xticklabels([dates[i][5:] for i in range(0, len(dates), step)], fontsize=8, rotation=0)
    ax.set_ylabel("sorteios/dia")
    ax.set_title("Sorteios completos por dia (ultimos 30)")
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(outpath, facecolor=PALETA["bg"])
    plt.close(fig)
    return True


def main(raiz, outdir):
    if not HAS_MPL:
        print(f"plots: matplotlib indisponivel ({MPL_ERR}); pulando")
        return []
    if DASH is None:
        print("plots: dashboard.py nao importavel; pulando")
        return []
    os.makedirs(outdir, exist_ok=True)
    D = DASH.collect(raiz)
    feitos = []
    if D["h1"]["series"]:
        p = os.path.join(outdir, "h1.png")
        if plot_h1(D["h1"]["series"], D["h1"]["goal"], D["h1"]["p0"], p):
            feitos.append(p)
    if D["strategies"]:
        p = os.path.join(outdir, "strategies.png")
        if plot_strategies(D["strategies"], p):
            feitos.append(p)
    if D["hourly"]:
        p = os.path.join(outdir, "heatmap.png")
        if plot_heatmap(D["hourly"], p):
            feitos.append(p)
    if D["draws_per_day"]:
        p = os.path.join(outdir, "draws.png")
        if plot_draws_per_day(D["draws_per_day"], p):
            feitos.append(p)
    for f in feitos:
        print(f"  plot: {f} ({os.path.getsize(f)} bytes)")
    print(f"plots: {len(feitos)} PNGs gerados em {outdir}")
    return feitos


if __name__ == "__main__":
    raiz = sys.argv[1] if len(sys.argv) > 1 else "."
    outdir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(raiz, "site", "plots")
    try:
        main(raiz, outdir)
    except Exception as e:
        print(f"ERRO: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)
