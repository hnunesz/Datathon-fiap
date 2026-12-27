import os

import requests


class ErroDePrevisao(RuntimeError):
    pass


def destino():
    """Endpoint do Databricks, se configurado; senão, servidor local do MLflow."""
    host, token = os.getenv("DATABRICKS_HOST"), os.getenv("DATABRICKS_TOKEN")
    if host and token:
        nome = os.getenv("SERVING_ENDPOINT", "passos-magicos-acompanhamento")
        host = host.rstrip("/")
        host = host if host.startswith("http") else f"https://{host}"
        return f"{host}/serving-endpoints/{nome}/invocations", {"Authorization": f"Bearer {token}"}
    return os.getenv("MODELO_URL", "http://127.0.0.1:5001/invocations"), {}


def prever(registros, timeout=120):
    url, cabecalho = destino()
    try:
        resposta = requests.post(url, json={"dataframe_records": registros}, headers=cabecalho, timeout=timeout)
    except requests.RequestException as erro:
        raise ErroDePrevisao(f"Serviço de previsão indisponível: {type(erro).__name__}") from erro
    if resposta.status_code != 200:
        raise ErroDePrevisao(f"HTTP {resposta.status_code}: {resposta.text[:300]}")
    return resposta.json()["predictions"]
