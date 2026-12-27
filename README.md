# Passos Mágicos: apoio ao acompanhamento de estudantes

Pipeline de Machine Learning do Datathon Fase 5 (Pós Tech, Databricks e Passos Mágicos). Estima a chance de um estudante terminar o **próximo ano** em Quartzo ou Ágata, as duas faixas mais baixas do INDE.

A previsão é um sinal para iniciar uma conversa pedagógica. Não é diagnóstico nem decide nada sobre o estudante.

## Resultado

Teste em 2024 → 2025, estudantes de 11 anos ou mais:

| | Modelo (versão 3) | Regra atual (já está em Quartzo ou Ágata) |
|---|---|---|
| PR-AUC | **0,766** | 0,594 |
| Recall | **0,809** | 0,596 |
| Precision | 0,641 | **0,742** |
| Estudantes sinalizados | 47% | 30% |

O modelo encontra 152 dos 188 casos, contra 112 da regra. Em troca, gera 85 alertas falsos, contra 39.

O que é preciso saber ao ler esses números:

- **Duas versões foram reprovadas** no quality gate antes da aprovada. A v3 tirou do escopo os estudantes de até 10 anos, porque o recall deles não chegava a 60%.
- **O resultado da v3 é otimista.** A decisão de escopo veio do próprio teste. A confirmação depende dos dados de 2026.
- **O modelo usa só o INDE.** Random Forest, Gradient Boosting e a regressão com 10 variáveis não o superaram na validação. Na prática, ele sinaliza quem tem INDE abaixo de cerca de 7,5 e informa uma probabilidade.

## Definição do problema

| Item | Definição |
|---|---|
| Objetivo | Apoiar a priorização de conversas pedagógicas |
| Alvo | Pedra do ano *t+1* em Quartzo ou Ágata |
| População | Estudantes com INDE em *t* que continuam no programa em *t+1*, com 11 anos ou mais |
| Unidade de análise | Um estudante em um ano |
| Momento da previsão | Fim do ano letivo *t*, com o INDE fechado |
| Exemplos | 570 (2022→23), 678 (2023→24) e 741 (2024→25) |

`Atingiu PV` não serviu de alvo porque só existe em 2022.

## Como executar no Databricks

1. No workspace, crie uma **Git folder** apontando para este repositório.
2. Abra `notebooks/01_data_quality_and_features` e execute. Na primeira vez ele cria o schema `workspace.passos_magicos` e o volume `raw`, e para por falta da planilha.
3. Em **Catalog → workspace → passos_magicos → raw**, envie `BASE DE DADOS PEDE - DATATHON.xlsx` com esse nome.
4. Execute os notebooks 01, 02, 03 e 04 em ordem.
5. O notebook 03 cria o endpoint `passos-magicos-acompanhamento`. A primeira criação pode demorar vários minutos.

Se o catálogo tiver outro nome, altere `CATALOGO` em `src/config.py`.

## Como executar localmente

Requer Python 3.12. Coloque a planilha em `dados/`.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pytest
jupyter nbconvert --to notebook --execute --inplace notebooks/01_data_quality_and_features.ipynb
```

Repita o último comando para 02, 03 e 04. Fora do Databricks, as tabelas viram Parquet e o registro usa SQLite em `saida_local/`.

## Consumir o modelo

Cliente de linha de comando, com pares `INDE:idade`:

```
python app/cliente.py 6.4:13 8.9:15
```

Interface: `streamlit run app/app.py`

Os dois usam o endpoint do Databricks quando `DATABRICKS_HOST` e `DATABRICKS_TOKEN` estão definidos no ambiente. Sem eles, usam um servidor local:

```
set MLFLOW_TRACKING_URI=sqlite:///saida_local/mlflow.db
mlflow models serve -m "models:/passos_magicos_acompanhamento@champion" --env-manager local -p 5001
```

No PowerShell, troque a primeira linha por `$env:MLFLOW_TRACKING_URI="sqlite:///saida_local/mlflow.db"`.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `notebooks/` | Qualidade e features, treino, registro e deploy, monitoramento |
| `src/` | Código reutilizado pelos notebooks, app e testes |
| `app/` | Cliente de linha de comando e interface |
| `tests/` | Validação de entrada, ligação entre anos, vazamento, gate e drift |
| `docs/` | Arquitetura, model card, plano de monitoramento e evidências |
| `apresentacao/` | Relatório técnico em slides |

## Privacidade

A planilha não é versionada. Nome, nascimento, escola, turma, avaliadores e recomendação psicológica são descartados antes da primeira gravação. A aba de 2025 traz nomes reais de avaliadores, por isso **não publique a planilha**.

## Limitações do ambiente

As evidências em `docs/evidencias` vêm da execução no **Databricks Free Edition** em 27/12/2026, exceto `teste_rest_local.txt`. As imagens em `docs/evidencias/capturas` são recortes das execuções exportadas do Databricks e do app consultando o endpoint. As métricas de teste são iguais às da execução local. As saídas gravadas nos notebooks são da execução local. O endpoint escala a zero, então a primeira chamada depois de um tempo parado demora mais. A Free Edition limita o número de endpoints ativos e não garante disponibilidade. Se o endpoint não puder ser criado, o notebook 03 registra o motivo e usa a versão `champion` carregada do registro, sem dizer que houve deploy.
