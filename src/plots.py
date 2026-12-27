import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, precision_recall_curve

AZUL, LARANJA, CINZA, TEXTO = "#257de0", "#f47230", "#b8bcc2", "#404040"
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": CINZA, "text.color": TEXTO, "axes.labelcolor": TEXTO,
                     "xtick.color": TEXTO, "ytick.color": TEXTO, "figure.dpi": 130, "axes.titlelocation": "left"})


def _limpar_eixo_x(ax):
    ax.spines["bottom"].set_visible(False)
    ax.set_xticks([])


def prevalencia(resumo):
    fig, ax = plt.subplots(figsize=(6.5, 3))
    y = np.arange(len(resumo))[::-1]
    ax.barh(y, resumo["prevalencia_alvo"], color=AZUL, height=0.5)
    for yi, (_, r) in zip(y, resumo.iterrows()):
        ax.text(r["prevalencia_alvo"] + 0.005, yi, f"{r['prevalencia_alvo']:.0%} (n={r['ligados']})", va="center")
    ax.set_yticks(y, resumo["transicao"].str.replace("->", " → "))
    ax.set_xlim(0, 0.5)
    _limpar_eixo_x(ax)
    ax.set_title("Alunos em Quartzo ou Ágata no ano seguinte")
    fig.tight_layout()
    return fig


def comparacao(resultados):
    r = resultados.sort_values("pr_auc")
    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.barh(r["modelo"], r["pr_auc"], color=[AZUL if p == "candidato" else CINZA for p in r["papel"]], height=0.6)
    for i, v in enumerate(r["pr_auc"]):
        ax.text(v + 0.01, i, f"{v:.3f}", va="center")
    ax.set_xlim(0, 0.9)
    _limpar_eixo_x(ax)
    ax.set_title("PR-AUC na validação\nAzul: candidatos. Cinza: baselines.", x=-0.3)
    fig.tight_layout()
    return fig


def precisao_recall(y, prob, limiar, regra=None, titulo=""):
    p, r, _ = precision_recall_curve(y, prob)
    y, sinal = np.asarray(y), np.asarray(prob) >= limiar
    fig, ax = plt.subplots(figsize=(5.4, 4))
    ax.plot(r, p, color=AZUL, lw=2)
    ax.axhline(y.mean(), color=CINZA, ls="--", lw=1)
    ax.text(0.01, y.mean() + 0.015, "prevalência", fontsize=9)
    ponto = (y[sinal].sum() / y.sum(), y[sinal].mean())
    ax.scatter(*ponto, color=AZUL, s=60, zorder=3, edgecolor="white")
    ax.annotate("limiar do modelo", ponto, xytext=(8, 8), textcoords="offset points", fontsize=9)
    if regra is not None:
        marcados = np.asarray(regra) == 1
        ponto = (y[marcados].sum() / y.sum(), y[marcados].mean())
        ax.scatter(*ponto, color=LARANJA, s=60, zorder=3, edgecolor="white", marker="s")
        ax.annotate("regra da Pedra atual", ponto, xytext=(8, 8), textcoords="offset points", fontsize=9)
    ax.set(xlabel="Recall", ylabel="Precision", xlim=(0, 1.02), ylim=(0, 1.05),
           title=f"{titulo} PR-AUC {average_precision_score(y, prob):.3f}".strip())
    fig.tight_layout()
    return fig


def calibracao(y, prob, titulo="Calibração"):
    grupos = pd.qcut(prob, 8, duplicates="drop")
    t = pd.DataFrame({"y": np.asarray(y), "p": prob}).groupby(grupos, observed=True).mean()
    fig, ax = plt.subplots(figsize=(4.6, 4))
    ax.plot([0, 1], [0, 1], color=CINZA, ls="--", lw=1)
    ax.plot(t["p"], t["y"], color=AZUL, lw=2, marker="o", ms=7, markeredgecolor="white")
    ax.set(xlabel="Probabilidade prevista", ylabel="Frequência observada", xlim=(0, 1), ylim=(0, 1), title=titulo)
    fig.tight_layout()
    return fig
