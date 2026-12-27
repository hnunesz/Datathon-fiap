import numpy as np
import pandas as pd

LIMITES = {"psi_atencao": 0.10, "psi_critico": 0.25, "taxa_erro": 0.05, "variacao_sinalizados": 0.15}


def psi(referencia, atual, faixas=10):
    referencia, atual = pd.Series(referencia).dropna(), pd.Series(atual).dropna()
    cortes = np.unique(np.quantile(referencia, np.linspace(0, 1, faixas + 1)))
    cortes[0], cortes[-1] = -np.inf, np.inf
    r = np.histogram(referencia, cortes)[0] / len(referencia)
    a = np.histogram(atual, cortes)[0] / len(atual)
    r, a = np.clip(r, 1e-4, None), np.clip(a, 1e-4, None)
    return float(((a - r) * np.log(a / r)).sum())


def situacao_psi(valor):
    if valor >= LIMITES["psi_critico"]:
        return "critico"
    return "atencao" if valor >= LIMITES["psi_atencao"] else "estavel"


def relatorio(ref_entrada, ref_saida, entrada, saida):
    linhas = []
    for coluna in ref_entrada.columns:
        valor = psi(ref_entrada[coluna], entrada[coluna])
        linhas.append({"sinal": f"psi_{coluna}", "valor": valor, "situacao": situacao_psi(valor)})
    ok, ref_ok = saida[saida["status"] == "ok"], ref_saida[ref_saida["status"] == "ok"]
    valor = psi(ref_ok["probabilidade"], ok["probabilidade"])
    linhas.append({"sinal": "psi_probabilidade", "valor": valor, "situacao": situacao_psi(valor)})
    erro = (saida["status"] == "erro").mean()
    linhas.append({"sinal": "taxa_entradas_invalidas", "valor": erro,
                   "situacao": "critico" if erro > LIMITES["taxa_erro"] else "estavel"})
    linhas.append({"sinal": "taxa_fora_do_escopo", "valor": (saida["status"] == "fora_do_escopo").mean(),
                   "situacao": "informativo"})
    dif = (ok["sinalizado"] == "sim").mean() - (ref_ok["sinalizado"] == "sim").mean()
    linhas.append({"sinal": "variacao_taxa_sinalizados", "valor": dif,
                   "situacao": "atencao" if abs(dif) > LIMITES["variacao_sinalizados"] else "estavel"})
    return pd.DataFrame(linhas).round({"valor": 4})
