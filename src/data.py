import datetime as dt
import re
import unicodedata

import numpy as np
import pandas as pd

from src import config

COLUNAS_PESSOAIS = r"^(nome|nome_anonimizado|data_de_nasc|ano_nasc|escola|turma|rec_psicologia|avaliador\d)$"
SINONIMOS = {"matem": "mat", "portug": "por", "ingles": "ing", "defas": "defasagem", "idade_22": "idade"}
PEDRAS = {"quartzo": "Quartzo", "agata": "Ágata", "ametista": "Ametista", "topazio": "Topázio"}
GENEROS = {"menina": "Feminino", "menino": "Masculino", "feminino": "Feminino", "masculino": "Masculino"}


def _ascii(texto):
    return unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().strip().lower()


def nome_coluna(texto):
    return re.sub(r"[^a-z0-9]+", "_", _ascii(texto)).strip("_")


def ler_bruto(caminho):
    abas = pd.read_excel(caminho, sheet_name=None)
    return {ano: abas[f"PEDE{ano}"] for ano in config.ANOS}


def minimizar(df):
    """Remove dados pessoais e colunas vazias antes de qualquer gravação."""
    df = df.rename(columns=nome_coluna)
    df = df.loc[:, ~df.columns.duplicated()]
    pessoais = [c for c in df.columns if re.match(COLUNAS_PESSOAIS, c)]
    return df.drop(columns=pessoais).dropna(axis=1, how="all")


def _idade(valor):
    # Em 2023 parte das idades virou data no Excel: 1900-01-08 representa 8.
    if isinstance(valor, (dt.datetime, dt.date)):
        return float(valor.day)
    return pd.to_numeric(valor, errors="coerce")


def _fase(valor):
    texto = _ascii(valor)
    if texto.startswith("alfa"):
        return 0.0
    achado = re.search(r"\d+", texto)
    return float(achado.group()) if achado else np.nan


def padronizar(bronze, ano):
    df = bronze.rename(columns=SINONIMOS)
    curto = str(ano)[2:]
    inde = f"inde_{curto}" if ano == 2022 else f"inde_{ano}"
    pedra = f"pedra_{curto}" if ano == 2022 else f"pedra_{ano}"
    saida = pd.DataFrame({
        "ano": ano,
        "ra": df["ra"].astype(str),
        "genero": df["genero"].map(lambda v: GENEROS.get(_ascii(v))),
        "idade": df["idade"].map(_idade).astype(float),
        "anos_programa": (ano - df["ano_ingresso"]).astype(float),
        "fase": df["fase"].map(_fase),
    })
    for coluna in ["iaa", "ieg", "ips", "ida", "ipv", "ian", "mat", "por"]:
        saida[coluna] = pd.to_numeric(df[coluna], errors="coerce").clip(0, 10)
    saida["inde"] = pd.to_numeric(df[inde], errors="coerce")
    saida["pedra"] = df[pedra].map(lambda v: PEDRAS.get(_ascii(v)))
    # Zero em autoavaliação aparece concentrado (190 casos em 2023) e é lido como não respondido.
    saida["iaa"] = saida["iaa"].replace(0, np.nan)
    for anterior in (ano - 1, ano - 2):
        coluna = f"inde_{str(anterior)[2:]}"
        saida[f"inde_menos_{ano - anterior}"] = (
            pd.to_numeric(df[coluna], errors="coerce") if coluna in df and anterior >= 2022 else np.nan
        )
    return saida


def coerencia_ra(atual, seguinte):
    """Parcela dos RAs em comum cujo INDE confere com o histórico do ano seguinte."""
    par = atual[["ra", "inde"]].merge(seguinte[["ra", "inde_menos_1"]], on="ra").dropna()
    return float(((par["inde"] - par["inde_menos_1"]).abs() < 0.01).mean()) if len(par) else 0.0


def ligar_anos(atual, seguinte, minimo=0.95):
    """Liga o mesmo aluno em anos consecutivos.

    Usa o RA quando ele é coerente. Quando foi refeito (2025), usa o histórico
    de INDE que a própria base traz e descarta chaves ambíguas.
    """
    resultado = seguinte[["ra", "genero", "inde", "pedra", "inde_menos_1", "inde_menos_2"]].rename(
        columns={"inde": "inde_seguinte", "pedra": "pedra_seguinte", "ra": "ra_seguinte"})
    if coerencia_ra(atual, seguinte) >= minimo:
        ligado = atual.merge(resultado[["ra_seguinte", "inde_seguinte", "pedra_seguinte"]],
                             left_on="ra", right_on="ra_seguinte")
        return ligado.drop(columns="ra_seguinte"), "ra"

    chaves = ["genero", "k_inde", "k_anterior"]
    esquerda = atual.dropna(subset=["inde"]).assign(
        k_inde=lambda d: d["inde"].round(4), k_anterior=lambda d: d["inde_menos_1"].round(3).fillna(-1))
    direita = resultado.dropna(subset=["inde_menos_1"]).assign(
        k_inde=lambda d: d["inde_menos_1"].round(4), k_anterior=lambda d: d["inde_menos_2"].round(3).fillna(-1))
    esquerda = esquerda[~esquerda.duplicated(chaves, keep=False)]
    direita = direita[~direita.duplicated(chaves, keep=False)]
    ligado = esquerda.merge(direita[chaves + ["inde_seguinte", "pedra_seguinte"]], on=chaves)
    return ligado.drop(columns=["k_inde", "k_anterior"]), "historico_inde"


def validar(prata):
    """Verificações de qualidade. Severidade 'critica' interrompe o pipeline."""
    linhas = []

    def registrar(verificacao, ano, valor, ok, severidade, detalhe):
        linhas.append({"verificacao": verificacao, "ano": ano, "valor": round(float(valor), 4),
                       "status": "ok" if ok else ("falha" if severidade == "critica" else "alerta"),
                       "severidade": severidade, "detalhe": detalhe})

    for ano, df in prata.groupby("ano"):
        dup = df["ra"].duplicated().sum()
        registrar("ra_duplicado", ano, dup, dup == 0, "critica", "RA deve ser único no ano")
        nao_numericas = [c for c in config.INDICADORES if not pd.api.types.is_numeric_dtype(df[c])]
        registrar("tipos_numericos", ano, len(nao_numericas), not nao_numericas, "critica", "Indicadores numéricos")
        fora = sum(((df[c] < 0) | (df[c] > 10)).sum() for c in config.INDICADORES)
        registrar("fora_da_faixa_0_10", ano, fora, fora == 0, "critica", "Indicadores entre 0 e 10")
        idade = (~df["idade"].between(5, 30)).sum()
        registrar("idade_implausivel", ano, idade, idade == 0, "aviso", "Idade esperada entre 5 e 30")
        nulos = df["inde"].isna().mean()
        registrar("inde_ausente", ano, nulos, nulos <= 0.05, "aviso", "Sem INDE o aluno sai da população")
        auto = df["iaa"].isna().mean()
        registrar("iaa_ausente_ou_zero", ano, auto, auto <= 0.05, "aviso", "Zero tratado como ausente")
        com = df.dropna(subset=["inde", "pedra"])
        baixa = com["pedra"].isin(config.PEDRAS_ALVO)
        erro = ((com["inde"] < 6.99) & ~baixa | (com["inde"] > 7.03) & baixa).sum()
        registrar("pedra_incoerente_com_inde", ano, erro, erro == 0, "aviso", "Corte Ágata/Ametista em 7,0")
    for ano in config.ANOS[:-1]:
        taxa = coerencia_ra(prata[prata["ano"] == ano], prata[prata["ano"] == ano + 1])
        registrar("ra_coerente_com_ano_seguinte", ano, taxa, taxa >= 0.95, "aviso",
                  "Abaixo de 95% o RA foi refeito e não serve como chave")
    return pd.DataFrame(linhas)


def exigir_qualidade(relatorio):
    falhas = relatorio[relatorio["status"] == "falha"]
    if len(falhas):
        raise ValueError("Validação crítica falhou:\n" + falhas.to_string(index=False))
