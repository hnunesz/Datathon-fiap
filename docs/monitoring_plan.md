# Monitoramento e governança

## Sinais

| Sinal | Frequência | Atenção | Crítico | Ação |
|---|---|---|---|---|
| PSI do INDE, da idade e da probabilidade | Cada lote | 0,10 | 0,25 | Atenção: investigar. Crítico: suspender o uso |
| Entradas inválidas | Cada lote | | acima de 5% | Verificar a origem dos dados |
| Variação da taxa de sinalizados | Cada lote | 15 p.p. | | Conferir a mudança na população |
| Fora do escopo | Cada lote | informativo | | Garantir avaliação humana do grupo |
| Latência e erros HTTP do endpoint | Semanal | p95 acima de 2 s | erros acima de 1% | Verificar o endpoint |
| PR-AUC, recall, calibração e recall por segmento | Anual | | abaixo do quality gate | Retirar o alias `champion` e retreinar |

O resultado real só aparece um ano depois da previsão. Até lá, drift é indício e não prova de perda de qualidade.

## Situação do lote de 2025

| Sinal | Valor | Situação |
|---|---|---|
| PSI do INDE | 0,133 | Atenção |
| PSI da probabilidade | 0,162 | Atenção |
| PSI da idade | 0,082 | Estável |
| Entradas inválidas | 0% | Estável |
| Variação de sinalizados | -5 p.p. | Estável |
| Fora do escopo | 31% | Informativo |

O INDE de 2025 tem distribuição diferente da usada no treino, o que combina com a mudança das fases. **Antes de usar as previsões de 2025, confirme com a ONG se a fórmula do INDE mudou.**

## Reavaliação

Repetir os notebooks 01 a 03 no fechamento de cada ano, ou quando mudar a fórmula do INDE, o corte das Pedras ou as fases. Uma versão nova só substitui a atual se passar no mesmo gate. Para voltar atrás, basta apontar `champion` para a versão anterior e atualizar o endpoint.

## Uso responsável

- Mostrar sempre a probabilidade, o aviso e o fato de que a decisão é da equipe.
- Não exibir o sinal ao estudante ou à família como rótulo.
- Quem não foi sinalizado continua com direito ao acompanhamento regular.
- Registrar quando a equipe discordar do sinal. Isso ajuda a revisar o modelo.

## Privacidade e segurança

- Dados pessoais são descartados antes da gravação. O log de previsões não guarda RA.
- O RA é um pseudônimo e continua sendo dado pessoal: tabelas prata e ouro só para quem opera o pipeline.
- Permissão mínima no Unity Catalog e no endpoint. Tokens só em secrets ou variáveis de ambiente.
- Sugestão: guardar o log de previsões por dois anos, tempo de comparar com o resultado real.
