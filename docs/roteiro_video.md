# Roteiro do vídeo (até 5 minutos)

Grave a tela no Databricks, com os notebooks já executados e o endpoint ativo. Pelo menos uma pessoa do grupo precisa aparecer.

| Tempo | Tela | O que dizer |
|---|---|---|
| 0:00 a 0:35 | Pessoa do grupo, slide 1 | Quem somos. Queremos estimar quem pode estar em Quartzo ou Ágata no próximo ano, para a equipe conversar antes. |
| 0:35 a 1:20 | Notebook 01 e tabelas no Catalog | Bronze, prata e ouro. O RA foi refeito em 2025, e um join direto misturaria alunos. |
| 1:20 a 2:10 | Experimento no MLflow, comparando runs | Dois baselines e quatro candidatos. O mais simples venceu na validação. |
| 2:10 a 3:00 | Notebook 03, tabela do gate, e o modelo no Catalog | Duas versões reprovadas. A terceira só atende 11 anos ou mais. Mostrar o alias champion. |
| 3:00 a 4:10 | Endpoint em Serving e app | Enviar 6,8 com 14 anos, depois 6,0 com 9 anos e, por fim, INDE 15. |
| 4:10 a 4:40 | Notebook 04 | Drift de 2025 em atenção e o que faríamos. |
| 4:40 a 5:00 | Pessoa do grupo | O modelo apoia e não decide. Próximo passo: confirmar com 2026. |

**Antes de gravar:** faça uma chamada ao endpoint, porque ele hiberna e a primeira resposta demora. Feche qualquer tela com token.

## Perguntas prováveis

- **Por que só o INDE?** Os demais indicadores já compõem o INDE, e modelos maiores não o superaram na validação.
- **Então por que usar modelo?** Ele dá uma probabilidade e um corte escolhido pelo custo do erro. Encontra 81% dos casos, contra 60% da regra atual, com mais alertas falsos.
- **Vocês ajustaram até passar?** Os critérios não mudaram. A v3 reduziu o escopo depois de ver o teste, e declaramos que o número é otimista.
