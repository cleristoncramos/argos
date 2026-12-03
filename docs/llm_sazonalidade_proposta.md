# Explicação assistida em "Padrões Sazonais" — proposta

**Situação:** proposta do desenvolvedor, 02/12/2026, **aprovada pelo orientador em 02/12/2026** (os dois gráficos, 8 anos mantidos, avaliação humana, critério 5 de 6). Implementada; avaliação cega com o critério cumprido (6 de 6, nenhum item pior) e declaração formal do orientador em 02/12/2026, que liberou o modelo nos dois gráficos. Ver `docs/pibiti/decisoes_orientador.md`. A explicação assistida está liberada só para os cinco recursos validados na avaliação humana (sínteses e gráficos). A sazonalidade seria o sexto.

## 1. Por que a sazonalidade é a candidata mais madura

| Ponto | Situação |
| --- | --- |
| Contexto do protocolo | Já existe: `chart_type = "sazonalidade"`, com os tipos "mês de maior e de menor média" e "frequência histórica" (casos M dos conjuntos) |
| Ressalva de amostra limitada | Já é verificada (regra 9a e verificação 13a), com os quatro elementos: número, anos da amostra, dispersão e não repetição |
| Validação automática | O v1.2 passou nas 17 verificações nos 8 casos M do `fase3-v1`, nas duas execuções (16 de 16), e o v1.1, em 7 de 8 no `fase2-v1` |
| Template de reserva | Compõe e passa nas verificações os casos de sazonalidade e de frequência (6 de 6 no `fase3-v1`). Não cobre a comparação entre períodos, porque o compositor congelado está fixo em 2021 |
| Avaliação humana | **Nunca foi feita nos casos M.** A rubrica das rodadas 2 e 3 cobriu só sínteses e gráficos |

## 2. Desenho na tela (proposto)

A seção "Padrões Sazonais" da Análise Individual tem dois gráficos. Cada um ganharia um ícone ✨, no mesmo padrão dos outros (só o botão "Explicar" antes de gerar; cabeçalho carmim, texto justificado e template em falha depois).

| Gráfico | Explicação | Contexto (o mesmo dos casos M) |
| --- | --- | --- |
| Mapa de calor (mês × ano) | Frequência histórica: a proporção de meses e de anos positivos e a dispersão do retorno anual no período | `frequencia_historica` |
| Retorno médio por mês | O mês de maior e o de menor média, cada um com média, mediana, mínimo, máximo, dispersão e anos positivos | `sazonalidade`, com **dois contextos** (maior e menor), gerados juntos e mostrados em sequência na mesma caixa |

**Ponto de atenção: anos mínimos.** Pela regra dos casos M, um mês só entra na média com **pelo menos 8 anos** de dados. Na tela, que abre com 3 anos, o ícone diria "dados insuficientes" até o usuário escolher um período de 8 anos ou mais. Baixar esse mínimo muda a regra validada e exige decisão (ponto 2 da seção 5).

**Fora desta proposta:** a comparação entre períodos (o template não a cobre) e a tabela "Explorar anos e meses".

## 3. Validação proposta: avaliação humana sem chamadas novas

As saídas do v1.2 para os casos M do `fase3-v1` **já existem e foram aprovadas** na validação da rodada 3 (`resultados/validacao_r3_20261202T225517Z.jsonl`, duas execuções por caso). A avaliação humana pode usar essas saídas, sem nenhuma chamada nova:

- **Casos:** os 6 de sazonalidade e de frequência (M01, M02, M03, M05, M06 e M07).
- **Saídas:** o template e as duas execuções do v1.2, num total de **18 saídas**.
- **Avaliação:** os mesmos avaliadores, a mesma terceira avaliadora, as âncoras aprovadas e as planilhas no formato da tela.
- **Critério** (o mesmo da condição 5, aplicado a estes casos):
  - zero violação (já atendido: 16 de 16);
  - o modelo igual ou acima do template em pelo menos 70% dos casos, ou seja, **5 de 6**, por consenso das duas execuções;
  - nenhum item da rubrica pior que o template.
- **Custo:** nenhuma chamada. Só o tempo dos avaliadores, cerca de um terço da rodada anterior.
- **Limitação:** são só 6 casos, de dois ativos e de um único conjunto. O resultado vale como validação do recurso, não como generalização.

**Alternativa:** o orientador aceita a validação automática (16 de 16) e dispensa a avaliação humana. Isso é mais rápido, mas a camada passaria a exibir um recurso que nenhuma pessoa avaliou.

## 4. O que muda no código, depois da aprovação

1. Em `experiments/llm_v1_exp/tela.py`: montar os contextos de sazonalidade e de frequência a partir da série da tela, com as mesmas funções dos conjuntos (`medias.sazonalidade` e `medias.frequencia`, e `conjunto._contexto_media`).
2. O ícone nos dois gráficos da seção "Padrões Sazonais". No gráfico de barras, a caixa explica os dois meses em sequência.
3. Os mesmos limites de custo (por sessão, por dia e contador da tela). O gráfico de barras faz duas chamadas por explicação.
4. Testes do contexto montado na tela, dos dois ícones e da falta de anos mínimos.

## 5. Para o orientador decidir

1. **Escopo:** os dois gráficos (mapa de calor e retorno médio por mês) ou só um deles.
2. **Anos mínimos por mês:** manter 8, como nos casos validados, ou baixar. Baixar muda a regra e exigiria validação própria.
3. **Validação:** a avaliação humana dos 6 casos com as saídas já geradas (recomendada) ou a dispensa, aceitando a validação automática.
4. **Critério:** 5 de 6 casos igual ou acima do template e nenhum item pior, como na condição 5.
