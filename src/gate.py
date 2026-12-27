import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from src import config


def ic_ganho(y, prob, prob_regra, repeticoes=1000):
    """IC de 95% do ganho de PR-AUC sobre a regra, por bootstrap pareado."""
    y = np.asarray(y)
    rng = np.random.default_rng(config.SEMENTE)
    ganhos = []
    for _ in range(repeticoes):
        i = rng.integers(0, len(y), len(y))
        ganhos.append(average_precision_score(y[i], prob[i]) - average_precision_score(y[i], prob_regra[i]))
    return float(np.percentile(ganhos, 2.5)), float(np.percentile(ganhos, 97.5))


def avaliar(m_modelo, m_regra, ic_inferior, segmentos, criterios=config.CRITERIOS_GATE):
    grandes = segmentos[segmentos["positivos"] >= config.MIN_POSITIVOS_SEGMENTO]
    linhas = [
        ("ganho_pr_auc_sobre_regra", m_modelo["pr_auc"] - m_regra["pr_auc"], ">="),
        ("ic95_inferior_ganho_pr_auc", ic_inferior, ">"),
        ("roc_auc", m_modelo["roc_auc"], ">="),
        ("recall", m_modelo["recall"], ">="),
        ("precision", m_modelo["precision"], ">="),
        ("brier_skill", m_modelo["brier_skill"], ">="),
        ("ece_max", m_modelo["ece"], "<="),
        ("recall_minimo_segmento", grandes["recall"].min(), ">="),
    ]
    ops = {">=": lambda a, b: a >= b, ">": lambda a, b: a > b, "<=": lambda a, b: a <= b}
    tabela = pd.DataFrame([{"criterio": c, "obtido": round(float(v), 4), "regra": f"{op} {criterios[c]}",
                            "aprovado": bool(ops[op](v, criterios[c]))} for c, v, op in linhas])
    return tabela, bool(tabela["aprovado"].all())
