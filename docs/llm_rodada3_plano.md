# Rodada 3 da LLM (prompt v1.2) — desenho proposto

> **Calibração encerrada em 02/12/2026, na iteração 2** (28 de 28 aprovados). O v1.2 está congelado (`cfa583aab8f6` / `d2f35e788309`) e aguarda a ratificação do orientador.

**Situação:** proposta do desenvolvedor, 02/12/2026, depois da escolha do autor: "prompt v1.2 + nova validação". **Nenhuma chamada foi feita.** O v1.2 já está no código como versão de avaliação (hash do prompt `cfa583aab8f6`, impressão `d2f35e788309` desde a iteração 2 da calibração; na iteração 1 eram `0d02e1612b1d` e `0d7daacfd799`). A tela continua com o v1.1 aprovado (`a6851c23268c`) até a ratificação do v1.2.

## 1. O que o pedido muda

| Pedido | Onde se resolve | Reabre o portão? |
| --- | --- | --- |
| Um único parágrafo contínuo, rico em detalhes | Prompt (regra 2 e instruções por escopo) e tela (o resumo e o texto viram um só parágrafo) | Sim (prompt) |
| Datas sempre em dd/mm/aaaa | Prompt (regra 1a nova) e tela (conversão já feita em 02/12) | Sim (prompt) |
| Sem as seções "Limitações" e "O que não se pode concluir" | **Tela**: as seções deixam de aparecer. O modelo continua gerando esses campos, e o validador continua conferindo, porque eles fazem parte do esquema e dos textos fixos aprovados | Não (só exibição) |
| Conclusão: conteúdo real com motor autorizado; omitida sem motor | Já é assim: não há motor autorizado, e a conclusão fica oculta na tela desde 02/12 | Não |
| Manter a ressalva de amostra limitada, a indicação "Gerado por modelo…" e o template em falha | Mantidos; a indicação passa a citar o v1.2 depois da ratificação | Não |

**O que não muda:** o esquema de saída (`9a4cb5cb5a0c`), os cinco textos fixos (`95845577dba9`, condição 2), as 17 verificações e o limite de 900 caracteres por campo. A nota educativa continua na tela, como aviso obrigatório.

## 2. Prompt v1.2 (alterações sobre o v1.1)

1. **Regra 1a (nova), datas:** todas as datas dos textos em dd/mm/aaaa. A exceção é `filtros_aplicados`, que copia as datas do contexto.
2. **Regra 2, observação histórica:**
   - `texto` passa a ser **um único parágrafo contínuo, rico em detalhes, sem títulos, tópicos nem quebras de linha, com até 850 caracteres**;
   - a ordem das ideias é: o que aconteceu (com os números), o que isso significa no período e no ativo, e, na última frase, o que os dados não permitem concluir;
   - assim, o limite da evidência fica dentro do parágrafo que a tela mostra.
3. **Regra 9a, médias:** quando o parágrafo cita mais de uma média, mediana ou proporção, o número de anos, a dispersão e a frase da amostra limitada aparecem **uma única vez**, depois de todas as afirmações. Isso corrige a causa do bloqueio do M05 na validação da rodada 2, em que a ressalva foi repetida três vezes e o texto passou de 900 caracteres.
4. **Regra 11, didática:** "frases curtas" passa a ser "frases claras e sem jargão, ligadas entre si para o texto fluir".
5. **Saída, resumo:** 1 ou 2 frases, que abrem o mesmo parágrafo na tela, sem repetir os números do texto.
6. **Instruções por escopo:** pedem explicitamente "num único parágrafo contínuo".

## 3. Tela com o v1.2 (só depois da ratificação)

- Um parágrafo: o resumo seguido do texto da observação histórica, com as datas em dd/mm/aaaa.
- Sem os tópicos das métricas, sem "Limitações" e sem "O que não se pode concluir".
- Estimativa e conclusão só aparecem com modelo ou motor autorizado; hoje não aparecem.
- Abaixo do parágrafo: a indicação da origem e a nota educativa.
- O template em falha usa o mesmo formato de parágrafo único.

## 4. Rodada 3 (mesma regra da rodada 2)

1. **Calibração:** os 28 casos da fase1-v2, até 3 iterações registradas, Gemini, contador próprio.
2. **Validação:** 28 casos × 2 execuções (56 chamadas), teto de US$ 2, num conjunto **novo** (ponto 2 da seção 5), congelado com hash antes de qualquer chamada.
3. **Avaliação cega:**
   - os mesmos avaliadores, a mesma terceira avaliadora e as âncoras aprovadas (`3fd0ff1bfcd9`);
   - as planilhas mostram as duas fontes **no formato da tela**: parágrafo único, sem as seções ocultas.
4. **Critério da condição 5:** o mesmo da rodada 2. Zero violação, pelo menos 7 de 8 médias nas duas execuções, igual ou acima do template em pelo menos 70% dos casos S e G, nenhum item pior que o template, e S/G bloqueado conta como "abaixo".
5. **Custo previsto:** cerca de US$ 0,2 a 0,5 na calibração e US$ 0,3 na validação, mais o tempo dos avaliadores.

## 5. Pontos para o orientador decidir antes de começar

1. **Ratificar o desenho:** limitações e "o que não se pode concluir" continuam no JSON validado, mas deixam de aparecer na tela. Isso tira da vista do leitor um conteúdo que o protocolo considerava proteção. A âncora 3 de "calibração da incerteza" passa a ser julgada só pela última frase do parágrafo.
2. **Conjunto de validação:**
   - **(a) recomendado:** um conjunto novo, `fase3-v1`, com outras janelas do mesmo snapshot, montado e congelado antes;
   - **(b)** reutilizar o `fase2-v1`, que os avaliadores já viram com o v1.1 (familiaridade).
3. **Limite de 900 caracteres:** mantido. O prompt pede até 850. Se o parágrafo "rico em detalhes" precisar de mais espaço, aumentar o limite muda o validador (protocolo da DL1) e exige decisão própria.
4. **Formato das planilhas:** avaliar o formato da tela (recomendado), e não o JSON em blocos.
5. **Fragilidade encontrada no validador:** datas em dd/mm/aaaa no texto não são conferidas com o período do contexto; uma data inventada passaria. Na rodada 3, isso fica para a avaliação humana (fidelidade). Uma verificação nova de datas mudaria o validador e exigiria decisão própria.
