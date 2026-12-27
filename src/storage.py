from src import config


def _spark():
    from pyspark.sql import SparkSession

    return SparkSession.builder.getOrCreate()


def preparar_ambiente():
    if config.EM_DATABRICKS:
        spark = _spark()
        spark.sql(f"CREATE SCHEMA IF NOT EXISTS {config.CATALOGO}.{config.SCHEMA}")
        spark.sql(f"CREATE VOLUME IF NOT EXISTS {config.CATALOGO}.{config.SCHEMA}.raw")
    else:
        config.PASTA_LOCAL.mkdir(exist_ok=True)


def caminho_base():
    pasta = config.VOLUME if config.EM_DATABRICKS else str(config.RAIZ / "dados")
    return f"{pasta}/{config.ARQUIVO_BASE}"


def tabela(nome):
    return f"{config.CATALOGO}.{config.SCHEMA}.{nome}"


def salvar(df, nome, modo="overwrite"):
    """Grava em Delta no Databricks e em Parquet fora dele."""
    if config.EM_DATABRICKS:
        limpo = df.astype(object).where(df.notna(), None) if df.select_dtypes("object").shape[1] else df
        limpo = limpo.astype({c: t for c, t in df.dtypes.items() if t != object})
        opcao = "overwriteSchema" if modo == "overwrite" else "mergeSchema"
        _spark().createDataFrame(limpo).write.mode(modo).option(opcao, "true").saveAsTable(tabela(nome))
        return tabela(nome)
    destino = config.PASTA_LOCAL / f"{nome}.parquet"
    if modo == "append" and destino.exists():
        import pandas as pd

        df = pd.concat([pd.read_parquet(destino), df], ignore_index=True)
    df.to_parquet(destino, index=False)
    return destino.name


def ler(nome):
    if config.EM_DATABRICKS:
        return _spark().table(tabela(nome)).toPandas()
    import pandas as pd

    return pd.read_parquet(config.PASTA_LOCAL / f"{nome}.parquet")
