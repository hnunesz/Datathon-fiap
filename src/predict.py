import mlflow
import numpy as np
import pandas as pd
from mlflow.models import ModelSignature
from mlflow.types import ColSpec, Schema

AVISO = "Sinal de apoio à investigação pedagógica. Não é diagnóstico nem decisão sobre o estudante."
AVISO_ESCOPO = "Modelo não validado para esta idade. Siga com a avaliação pedagógica regular."
OBRIGATORIAS = ("inde", "idade")
LIMITES = {"idade": (5, 30), "anos_programa": (0, 20)}


def colunas_entrada(features):
    return list(dict.fromkeys([*features, "idade"]))


def validar_linha(linha, colunas):
    """Devolve a mensagem de erro ou None quando a entrada é válida."""
    for coluna in colunas:
        valor = linha.get(coluna)
        minimo, maximo = LIMITES.get(coluna, (0, 10))
        if valor is None or pd.isna(valor):
            if coluna in OBRIGATORIAS:
                return f"{coluna}: valor obrigatório ausente"
            continue
        if not np.isfinite(valor) or not minimo <= valor <= maximo:
            return f"{coluna}: {valor} fora da faixa {minimo} a {maximo}"
    return None


def faixa(prob, limiar):
    if prob < limiar:
        return "sem_sinal"
    return "atencao" if prob < (1 + limiar) / 2 else "prioridade"


class ModeloAcompanhamento(mlflow.pyfunc.PythonModel):
    def __init__(self, modelo, features, limiar, idade_minima=0):
        self.modelo = modelo
        self.features = features
        self.limiar = limiar
        self.idade_minima = idade_minima

    def predict(self, context, model_input, params=None):
        entrada = pd.DataFrame(model_input).reset_index(drop=True)
        saida = []
        for _, linha in entrada.iterrows():
            erro = validar_linha(linha, colunas_entrada(self.features))
            if erro or linha["idade"] < self.idade_minima:
                saida.append({"status": "erro" if erro else "fora_do_escopo", "probabilidade": np.nan,
                              "sinalizado": "nao_avaliado", "faixa": "nao_avaliado", "limiar": self.limiar,
                              "mensagem": erro or AVISO_ESCOPO})
                continue
            x = pd.DataFrame([linha[self.features]]).astype(float)
            prob = float(self.modelo.predict_proba(x)[0, 1])
            saida.append({"status": "ok", "probabilidade": round(prob, 4),
                          "sinalizado": "sim" if prob >= self.limiar else "nao",
                          "faixa": faixa(prob, self.limiar), "limiar": self.limiar, "mensagem": AVISO})
        return pd.DataFrame(saida)


def assinatura(features):
    entrada = Schema([ColSpec("double", f, required=f in OBRIGATORIAS) for f in colunas_entrada(features)])
    saida = Schema([ColSpec("string", "status"), ColSpec("double", "probabilidade", required=False),
                    ColSpec("string", "sinalizado"), ColSpec("string", "faixa"),
                    ColSpec("double", "limiar"), ColSpec("string", "mensagem")])
    return ModelSignature(inputs=entrada, outputs=saida)
