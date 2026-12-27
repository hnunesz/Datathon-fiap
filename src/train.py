import hashlib
import subprocess

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from src import config
from src.features import FEATURES_COMPLETAS, FEATURES_INDE


def _logistica():
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(C=0.1))


# complexidade: usada para desempatar em favor do modelo mais simples.
MODELOS = {
    "baseline_prevalencia": {"papel": "baseline", "complexidade": 0, "features": FEATURES_INDE,
                             "criar": lambda: DummyClassifier(strategy="prior")},
    "baseline_regra_pedra": {"papel": "baseline", "complexidade": 0, "features": ["regra_atual"],
                             "criar": lambda: make_pipeline(FunctionTransformer(), LogisticRegression(C=1e6))},
    "logistica_inde": {"papel": "candidato", "complexidade": 1, "features": FEATURES_INDE, "criar": _logistica},
    "logistica_indicadores": {"papel": "candidato", "complexidade": 2, "features": FEATURES_COMPLETAS,
                              "criar": _logistica},
    "random_forest": {"papel": "candidato", "complexidade": 3, "features": FEATURES_COMPLETAS,
                      "criar": lambda: make_pipeline(SimpleImputer(strategy="median"), RandomForestClassifier(
                          n_estimators=300, min_samples_leaf=15, random_state=config.SEMENTE))},
    "gradient_boosting": {"papel": "candidato", "complexidade": 4, "features": FEATURES_COMPLETAS,
                          "criar": lambda: HistGradientBoostingClassifier(
                              max_depth=3, learning_rate=0.05, max_iter=100, min_samples_leaf=20,
                              l2_regularization=1.0, random_state=config.SEMENTE)},
}


def treinar(nome, dados):
    spec = MODELOS[nome]
    return spec["criar"]().fit(dados[spec["features"]], dados["alvo"])


def pontuar(modelo, nome, dados):
    return modelo.predict_proba(dados[MODELOS[nome]["features"]])[:, 1]


def escolher_limiar(y, prob, recall_alvo=config.RECALL_ALVO):
    """Maior limiar que ainda atinge o recall desejado na validação."""
    validos = [t for t in np.unique(prob) if recall_score(y, prob >= t) >= recall_alvo]
    return float(max(validos))


def erro_calibracao(y, prob, faixas=10):
    grupos = pd.cut(prob, np.linspace(0, 1, faixas + 1), include_lowest=True)
    tab = pd.DataFrame({"y": np.asarray(y), "p": prob}).groupby(grupos, observed=True).agg(["mean", "size"])
    return float((abs(tab[("y", "mean")] - tab[("p", "mean")]) * tab[("y", "size")]).sum() / len(prob))


def metricas(y, prob, limiar):
    y = np.asarray(y)
    pred = prob >= limiar
    vn, fp, fn, vp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    brier = brier_score_loss(y, prob)
    return {
        "pr_auc": average_precision_score(y, prob), "roc_auc": roc_auc_score(y, prob), "brier": brier,
        "brier_skill": 1 - brier / (y.mean() * (1 - y.mean())), "ece": erro_calibracao(y, prob),
        "precision": precision_score(y, pred, zero_division=0), "recall": recall_score(y, pred),
        "f1": f1_score(y, pred), "taxa_sinalizados": pred.mean(), "prevalencia": y.mean(),
        "vp": int(vp), "fp": int(fp), "fn": int(fn), "vn": int(vn),
    }


def cv_por_aluno(nome, dados):
    """PR-AUC com o mesmo aluno sempre no mesmo fold."""
    spec = MODELOS[nome]
    folds = StratifiedGroupKFold(5, shuffle=True, random_state=config.SEMENTE)
    prob = cross_val_predict(spec["criar"](), dados[spec["features"]], dados["alvo"], groups=dados["ra"],
                             cv=folds, method="predict_proba")[:, 1]
    return average_precision_score(dados["alvo"], prob)


def selecionar(resultados):
    """Maior PR-AUC na validação; em empate técnico, vence o menos complexo."""
    cand = resultados[resultados["papel"] == "candidato"]
    empatados = cand[cand["pr_auc"] >= cand["pr_auc"].max() - config.EMPATE_TECNICO]
    return empatados.sort_values(["complexidade", "pr_auc"], ascending=[True, False]).iloc[0]["modelo"]


def por_segmento(dados, prob, limiar):
    base = dados.assign(prob=prob, sinal=prob >= limiar,
                        faixa_idade=pd.cut(dados["idade"], [0, 10, 13, 40], labels=["ate_10", "11_a_13", "14_ou_mais"]))
    linhas = []
    for coluna in ["genero", "faixa_idade"]:
        for valor, g in base.groupby(coluna, observed=True):
            pos = g[g["alvo"] == 1]
            linhas.append({"segmento": f"{coluna}={valor}", "n": len(g), "positivos": len(pos),
                           "prevalencia": g["alvo"].mean(), "recall": pos["sinal"].mean(),
                           "precision": g.loc[g["sinal"], "alvo"].mean()})
    return pd.DataFrame(linhas)


def escolher_limiar_por_segmento(dados, prob, recall_alvo=config.RECALL_ALVO):
    """Maior limiar que atinge o recall desejado no total e em cada segmento com positivos suficientes."""
    for t in sorted(np.unique(prob), reverse=True):
        seg = por_segmento(dados, prob, t)
        seg = seg[seg["positivos"] >= config.MIN_POSITIVOS_SEGMENTO]
        if recall_score(dados["alvo"], prob >= t) >= recall_alvo and (seg["recall"] >= recall_alvo).all():
            return float(t)
    raise ValueError("Nenhum limiar atinge o recall desejado em todos os segmentos.")


def versao_codigo():
    """Commit do Git, se houver, e hash do conteúdo de src/."""
    digest = hashlib.sha256()
    for arquivo in sorted((config.RAIZ / "src").glob("*.py")):
        digest.update(arquivo.read_bytes().replace(b"\r\n", b"\n"))
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=config.RAIZ, capture_output=True, text=True,
                                timeout=10, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        commit = "sem_git"
    return {"git_commit": commit, "hash_src": digest.hexdigest()[:16]}


def hash_dados(df):
    return hashlib.sha256(pd.util.hash_pandas_object(df, index=False).values.tobytes()).hexdigest()[:16]
