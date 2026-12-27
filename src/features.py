import pandas as pd

from src import config
from src.data import ligar_anos

FEATURES_INDE = ["inde"]
FEATURES_COMPLETAS = ["inde", "ida", "ieg", "ipv", "ips", "iaa", "mat", "por", "idade", "anos_programa"]


def montar_transicoes(prata):
    """Uma linha por aluno e ano t: indicadores de t e resultado de t+1."""
    partes, resumo = [], []
    for ano in config.ANOS[:-1]:
        atual, seguinte = prata[prata["ano"] == ano], prata[prata["ano"] == ano + 1]
        ligado, chave = ligar_anos(atual, seguinte)
        validos = ligado.dropna(subset=["inde", "pedra", "pedra_seguinte"]).copy()
        validos["alvo"] = validos["pedra_seguinte"].isin(config.PEDRAS_ALVO).astype(int)
        validos["regra_atual"] = validos["pedra"].isin(config.PEDRAS_ALVO).astype(int)
        validos["transicao"] = f"{ano}->{ano + 1}"
        partes.append(validos)
        com_inde = atual.dropna(subset=["inde"])
        fora = com_inde[~com_inde["ra"].isin(ligado["ra"])]
        dentro = com_inde[com_inde["ra"].isin(ligado["ra"])]
        resumo.append({
            "transicao": f"{ano}->{ano + 1}", "chave": chave, "alunos_com_inde": len(com_inde),
            "ligados": len(validos), "taxa_sem_resultado": round(len(fora) / len(com_inde), 3),
            "prevalencia_alvo": round(validos["alvo"].mean(), 3),
            "pedra_baixa_entre_ligados": round(dentro["pedra"].isin(config.PEDRAS_ALVO).mean(), 3),
            "pedra_baixa_entre_nao_ligados": round(fora["pedra"].isin(config.PEDRAS_ALVO).mean(), 3),
        })
    # Resultado de t+1 não segue para a tabela de treino, exceto o próprio alvo.
    gold = pd.concat(partes, ignore_index=True).drop(columns=["inde_seguinte", "pedra_seguinte"])
    return gold, pd.DataFrame(resumo)


def separar(gold):
    return {nome: gold[gold["transicao"] == t].reset_index(drop=True)
            for nome, t in {"treino": "2022->2023", "validacao": "2023->2024", "teste": "2024->2025"}.items()}
