import datetime as dt

import numpy as np
import pandas as pd
import pytest

from src import config
from src.data import exigir_qualidade, ligar_anos, minimizar, padronizar, validar
from src.features import FEATURES_COMPLETAS, montar_transicoes
from src.gate import avaliar
from src.monitoring import psi
from src.train import escolher_limiar, escolher_limiar_por_segmento, selecionar


def prata_falsa():
    """Quatro anos sintéticos, com o RA embaralhado no último, como na base real."""
    rng = np.random.default_rng(1)
    n, partes, anteriores = 80, [], {}
    for ano in config.ANOS:
        inde = rng.uniform(4, 9.9, n)
        d = pd.DataFrame({"ano": ano, "ra": [f"RA-{i}" for i in range(n)],
                          "genero": np.where(np.arange(n) % 2, "Feminino", "Masculino"),
                          "idade": 12.0, "anos_programa": 1.0, "fase": 2.0, "inde": inde})
        for c in ["iaa", "ieg", "ips", "ida", "ipv", "ian", "mat", "por"]:
            d[c] = 5.0
        d["pedra"] = np.select([inde < 6, inde < 7, inde < 8], ["Quartzo", "Ágata", "Ametista"], "Topázio")
        d["inde_menos_1"] = anteriores.get(ano - 1, np.nan)
        d["inde_menos_2"] = anteriores.get(ano - 2, np.nan)
        anteriores[ano] = inde
        if ano == 2025:
            d["ra"] = rng.permutation(d["ra"].to_numpy())
        partes.append(d)
    return pd.concat(partes, ignore_index=True)


def test_ra_refeito_e_detectado_e_ligacao_continua_correta():
    prata = prata_falsa()
    a, b = prata[prata["ano"] == 2024], prata[prata["ano"] == 2025]
    ligado, chave = ligar_anos(a, b)
    esperado = b.set_index(b["inde_menos_1"].round(6))["inde"]
    assert chave == "historico_inde" and len(ligado) == len(a)
    assert np.allclose(ligado["inde_seguinte"], esperado.loc[ligado["inde"].round(6)])
    alerta = validar(prata).query("verificacao == 'ra_coerente_com_ano_seguinte' and ano == 2024")
    assert alerta["status"].item() == "alerta"


def test_resultado_futuro_nao_chega_ao_treino():
    gold, _ = montar_transicoes(prata_falsa())
    assert not [c for c in gold.columns if "seguinte" in c]
    assert not {"ian", "fase", "pedra", "genero", "alvo", "ra"} & set(FEATURES_COMPLETAS)


def test_qualidade_critica_interrompe():
    prata = prata_falsa()
    prata.loc[0, "ida"] = 42
    with pytest.raises(ValueError, match="fora_da_faixa"):
        exigir_qualidade(validar(prata))


def test_dados_pessoais_sao_removidos_e_idade_corrigida():
    bruto = pd.DataFrame({"RA": ["RA-1"], "Nome Anonimizado": ["x"], "Data de Nasc": ["2010-01-01"],
                          "Escola": ["y"], "Avaliador1": ["z"], "Gênero": ["Menina"],
                          "Idade": [dt.datetime(1900, 1, 8)], "Ano ingresso": [2021], "Fase": ["FASE 2"],
                          "INDE 2023": [6.5], "Pedra 2023": ["Agata"], "Mat": [5], "Por": [5],
                          **{c: [5] for c in ["IAA", "IEG", "IPS", "IDA", "IPV", "IAN"]}})
    bronze = minimizar(bruto)
    assert not {"nome_anonimizado", "data_de_nasc", "escola", "avaliador1"} & set(bronze.columns)
    linha = padronizar(bronze, 2023).iloc[0]
    assert (linha["idade"], linha["fase"], linha["pedra"], linha["genero"]) == (8, 2, "Ágata", "Feminino")


def test_limiar_respeita_recall():
    y, p = np.array([0, 0, 1, 1, 1]), np.array([0.1, 0.6, 0.3, 0.7, 0.9])
    assert escolher_limiar(y, p, 0.6) == 0.7
    assert escolher_limiar(y, p, 1.0) == 0.3


def test_limiar_por_segmento_protege_o_grupo_mais_dificil():
    dados = pd.DataFrame({"alvo": 1, "genero": ["Feminino"] * 40 + ["Masculino"] * 60, "idade": 12.0})
    prob = np.r_[np.linspace(0.1, 0.5, 40), np.linspace(0.6, 0.9, 60)]
    limiar = escolher_limiar_por_segmento(dados, prob)
    assert (prob[:40] >= limiar).mean() >= 0.8
    assert limiar < escolher_limiar(dados["alvo"], prob)


def test_empate_tecnico_escolhe_o_mais_simples():
    r = pd.DataFrame({"modelo": ["simples", "complexo"], "papel": "candidato", "pr_auc": [0.735, 0.740],
                      "complexidade": [1, 3]})
    assert selecionar(r) == "simples"


def test_gate_reprova_quando_um_criterio_falha():
    m = {"pr_auc": 0.8, "roc_auc": 0.85, "recall": 0.8, "precision": 0.6, "brier_skill": 0.3, "ece": 0.05}
    seg = pd.DataFrame({"positivos": [50, 5], "recall": [0.8, 0.1]})
    assert avaliar(m, {"pr_auc": 0.6}, 0.1, seg)[1]
    assert not avaliar({**m, "recall": 0.5}, {"pr_auc": 0.6}, 0.1, seg)[1]
    assert not avaliar(m, {"pr_auc": 0.79}, -0.01, seg)[1]


def test_psi():
    base = np.linspace(0, 10, 500)
    assert psi(base, base) < 0.01
    assert psi(base, base + 4) > 0.25
