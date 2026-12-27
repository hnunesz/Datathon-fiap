# Arquitetura

```mermaid
flowchart LR
  X[Planilha PEDE<br>volume raw] --> B[Bronze<br>sem dados pessoais]
  B --> P[Prata<br>esquema único]
  P --> Q{Validações}
  Q -->|ok| O[Ouro<br>aluno, ano, alvo]
  O --> T[Treino e comparação<br>MLflow]
  T --> R[Registro<br>alias candidata]
  R --> G{Quality gate}
  G -->|reprovado| T
  G -->|aprovado| C[alias champion]
  C --> S[Model Serving]
  S --> A[Cliente e app]
  C --> L[Log de previsões e drift]
```

## Tabelas

| Tabela | Conteúdo |
|---|---|
| `bronze_pede_<ano>` | Aba original sem dados pessoais, em texto |
| `prata_indicadores` | Quatro anos no mesmo esquema |
| `qualidade_dados` | Resultado de cada validação |
| `ouro_transicoes` | Indicadores de *t* e alvo de *t+1* |
| `versoes_candidatas` | Run, política e limiar de cada versão final |
| `log_previsoes` | Entradas e saídas, sem RA |
| `log_monitoramento` | Sinais de drift por execução |

## Decisões

**Ligação entre 2024 e 2025.** O RA foi refeito em 2025: menos de 1% dos RAs em comum têm INDE compatível. A ligação usa INDE 2024, INDE 2023 e gênero, colunas da própria base. Foram ligados 741 alunos e chaves ambíguas foram descartadas. Na análise inicial, a data de nascimento coincidiu em 99,9% dos pares. Ela não é usada no pipeline.

**Validação temporal.** Treino em 2022→23, validação em 2023→24 e teste em 2024→25. O mesmo aluno pode aparecer em mais de um ano, como no uso real. Por isso há também uma validação cruzada agrupada por aluno e uma medida só com alunos inéditos no teste.

**Variáveis fora do modelo.**

| Variável | Motivo |
|---|---|
| Fase, IAN, defasagem | A escala das fases mudou em 2025 |
| IPP | Não existe em 2022 |
| Gênero, escola, tipo de instituição | Sensíveis ou atalho para condição social |
| Qualquer coluna de *t+1* | Só seria conhecida depois da previsão |

**Limiar.** Gravado dentro do modelo, para que todo consumidor aplique o mesmo critério.

**Contrato.** Entrada `inde` e `idade`. Valor fora da faixa devolve `status = erro` só naquela linha. Idade abaixo de 11 devolve `fora_do_escopo`. Coluna ausente ou texto é recusado pela assinatura (HTTP 400).
