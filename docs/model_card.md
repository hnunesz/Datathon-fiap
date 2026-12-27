# Model card

| | |
|---|---|
| Nome | `workspace.passos_magicos.passos_magicos_acompanhamento` |
| Versão aprovada | 3 (alias `champion`), política `v3_escopo_11_mais` |
| Tipo | Regressão logística com uma variável, o INDE do ano |
| Entrada | `inde` (0 a 10) e `idade` (5 a 30), ambas obrigatórias |
| Saída | `status`, `probabilidade`, `sinalizado`, `faixa`, `limiar`, `mensagem` |
| Limiar | 0,271, equivalente a INDE abaixo de cerca de 7,5 |

O número da versão vale para uma primeira execução limpa. Rodar o notebook 03 de novo cria novas versões.

## Uso previsto

Ajudar a equipe pedagógica a escolher com quem conversar primeiro no planejamento do ano seguinte.

**Não usar para:** decidir bolsa, promoção de fase, permanência ou desligamento; comparar estudantes; avaliar alunos de até 10 anos; prever saída do programa.

## Comparação na validação (2023 → 2024)

| Modelo | Papel | PR-AUC | PR-AUC com CV por aluno | ROC-AUC |
|---|---|---|---|---|
| **Logística com INDE** | candidato | **0,735** | 0,741 | 0,846 |
| Random Forest | candidato | 0,708 | 0,741 | 0,843 |
| Logística com 10 variáveis | candidato | 0,701 | 0,748 | 0,820 |
| Gradient Boosting | candidato | 0,679 | 0,731 | 0,831 |
| Regra da Pedra atual | baseline | 0,555 | 0,577 | 0,737 |
| Prevalência | baseline | 0,333 | 0,350 | 0,500 |

Na validação cruzada por aluno, a logística com 10 variáveis fica 0,007 à frente, dentro do empate técnico de 0,01. Vale o modelo mais simples.

## Quality gate no teste (2024 → 2025)

| Critério | Mínimo | v1 | v2 | v3 |
|---|---|---|---|---|
| Ganho de PR-AUC sobre a regra | 0,05 | 0,192 | 0,192 | 0,172 |
| Limite inferior do IC 95% do ganho | acima de 0 | 0,162 | 0,162 | 0,130 |
| ROC-AUC | 0,75 | 0,854 | 0,854 | 0,858 |
| Recall | 0,70 | **0,668** | 0,737 | 0,809 |
| Precision | 0,50 | 0,689 | 0,643 | 0,641 |
| Brier skill | 0,15 | 0,315 | 0,315 | 0,344 |
| Erro de calibração | até 0,10 | 0,078 | 0,078 | 0,068 |
| Pior recall por segmento | 0,60 | **0,514** | **0,554** | 0,766 |
| **Resultado** | | Reprovada | Reprovada | **Aprovada** |

- **v1:** limiar com 80% de recall geral na validação.
- **v2:** limiar com 80% de recall em cada segmento na validação.
- **v3:** limiar da v2, com resposta só para 11 anos ou mais. Cobre 68% dos alunos do teste.

Os critérios foram escritos antes da primeira avaliação no teste e não mudaram. Nenhum limiar foi ajustado no teste. Mas o teste foi consultado mais de uma vez e motivou o escopo da v3, então **o resultado dela é otimista**. Na escolha do alvo, a prevalência e a força isolada de alguns indicadores também foram vistas nos três períodos.

## Erros

| Estudantes de 11 anos ou mais | Sinalizados | Não sinalizados |
|---|---|---|
| Ficaram em Quartzo ou Ágata | 152 | 36 |
| Não ficaram | 85 | 228 |

- **Casos perdidos:** tinham INDE médio de 7,8 e caíram no ano seguinte. O modelo não tem como antecipar essa queda.
- **Por gênero:** recall de 78% para meninas e 84% para meninos.
- **Alunos inéditos (137):** recall de 80% e PR-AUC de 0,83.
- **Calibração:** entre 20% e 50%, a frequência real ficou acima da prevista. Leia a probabilidade como ordem de grandeza.

## Limitações

- **Permanência:** de 26% a 30% dos alunos com INDE não têm resultado no ano seguinte, e estão mais concentrados nas Pedras baixas. O modelo não os representa.
- **Alvo e entrada são o mesmo índice** em anos diferentes. O modelo mede persistência e não explica causas.
- **Mudança de régua:** as fases mudaram em 2025 e afetam o IAN, que entra no INDE.
- **Amostra pequena:** segmentos com menos de 30 casos positivos não são avaliados.
- **Autoavaliação igual a zero** foi tratada como não respondida. É uma suposição a confirmar com a ONG. Não afeta o modelo escolhido.
