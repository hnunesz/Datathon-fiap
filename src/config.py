import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
EM_DATABRICKS = "DATABRICKS_RUNTIME_VERSION" in os.environ

CATALOGO = os.getenv("PM_CATALOGO", "workspace")
SCHEMA = os.getenv("PM_SCHEMA", "passos_magicos")
VOLUME = f"/Volumes/{CATALOGO}/{SCHEMA}/raw"
ARQUIVO_BASE = "BASE DE DADOS PEDE - DATATHON.xlsx"
PASTA_LOCAL = RAIZ / "saida_local"
PASTA_EVIDENCIAS = RAIZ / "docs" / "evidencias"

NOME_CURTO = "passos_magicos_acompanhamento"
NOME_MODELO = f"{CATALOGO}.{SCHEMA}.{NOME_CURTO}" if EM_DATABRICKS else NOME_CURTO
EXPERIMENTO = "/Shared/passos-magicos-mlops" if EM_DATABRICKS else "passos-magicos-mlops"
ENDPOINT = "passos-magicos-acompanhamento"

ANOS = (2022, 2023, 2024, 2025)
PEDRAS_ALVO = ("Quartzo", "Ágata")
INDICADORES = ["iaa", "ieg", "ips", "ida", "ipv", "ian", "mat", "por", "inde"]

SEMENTE = 42
RECALL_ALVO = 0.80
EMPATE_TECNICO = 0.01

# Definido antes da primeira avaliação no conjunto de teste (2024 -> 2025).
CRITERIOS_GATE = {
    "ganho_pr_auc_sobre_regra": 0.05,
    "ic95_inferior_ganho_pr_auc": 0.0,
    "roc_auc": 0.75,
    "recall": 0.70,
    "precision": 0.50,
    "brier_skill": 0.15,
    "ece_max": 0.10,
    "recall_minimo_segmento": 0.60,
}
MIN_POSITIVOS_SEGMENTO = 30
IDADE_MINIMA_ESCOPO = 11
