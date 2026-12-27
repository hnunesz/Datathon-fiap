import numpy as np
import pandas as pd
import pytest
from mlflow.exceptions import MlflowException
from mlflow.models.utils import _enforce_schema

from src.features import FEATURES_INDE
from src.predict import AVISO, AVISO_ESCOPO, ModeloAcompanhamento, assinatura
from src.train import treinar


@pytest.fixture(scope="module")
def modelo():
    rng = np.random.default_rng(0)
    inde = rng.uniform(3, 10, 300)
    dados = pd.DataFrame({"inde": inde, "alvo": (inde + rng.normal(0, 1, 300) < 7).astype(int)})
    return ModeloAcompanhamento(treinar("logistica_inde", dados), FEATURES_INDE, 0.4, idade_minima=11)


def test_entrada_valida(modelo):
    r = modelo.predict(None, pd.DataFrame({"inde": [4.0, 9.5], "idade": [12.0, 15.0]}))
    assert list(r["status"]) == ["ok", "ok"]
    assert r["probabilidade"].is_monotonic_decreasing
    assert list(r["sinalizado"]) == ["sim", "nao"]
    assert (r["mensagem"] == AVISO).all()


@pytest.mark.parametrize("valor", [-1.0, 10.5, np.inf, np.nan])
def test_valor_invalido_nao_gera_previsao(modelo, valor):
    r = modelo.predict(None, pd.DataFrame({"inde": [valor], "idade": [12.0]})).iloc[0]
    assert r["status"] == "erro" and r["sinalizado"] == "nao_avaliado"
    assert np.isnan(r["probabilidade"]) and "inde" in r["mensagem"]


def test_linha_invalida_nao_derruba_o_lote(modelo):
    r = modelo.predict(None, pd.DataFrame({"inde": [5.0, 99.0, 8.0], "idade": 12.0}))
    assert list(r["status"]) == ["ok", "erro", "ok"]


def test_idade_fora_do_escopo_nao_recebe_probabilidade(modelo):
    r = modelo.predict(None, pd.DataFrame({"inde": [4.0, 4.0], "idade": [10.0, 11.0]}))
    assert list(r["status"]) == ["fora_do_escopo", "ok"]
    assert np.isnan(r["probabilidade"][0]) and r["mensagem"][0] == AVISO_ESCOPO


@pytest.mark.parametrize("entrada", [{"idade": [12.0]}, {"inde": ["sete"], "idade": [12.0]}])
def test_assinatura_rejeita_esquema_errado(entrada):
    with pytest.raises(MlflowException):
        _enforce_schema(pd.DataFrame(entrada), assinatura(FEATURES_INDE).inputs)
