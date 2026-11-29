# Índice das mensagens originais do orientador — linha preditiva (R6 a DV2)

**Finalidade:** fechar a última lacuna de auditoria da linha preditiva, que é o arquivamento das mensagens originais. Este índice **não reproduz nem parafraseia** o texto do orientador: cada linha aponta para o arquivo original, que o autor do projeto deve guardar fora do repositório e indicar na última coluna.

**Como preencher:**
- Para cada mensagem, guarde o original (e-mail exportado em `.eml` ou `.pdf`, ou captura da conversa) numa pasta fora do Git.
- Preencha data, remetente e caminho a partir do original.
- O resumo das decisões já registrado em [`decisoes_orientador.md`](decisoes_orientador.md) é do desenvolvedor e não substitui o original.
- Se uma data ou um remetente divergirem do registro, corrija o índice e anote a divergência em `decisoes_orientador.md`.

Todas as entradas abaixo foram registradas pelo desenvolvedor no dia em que o texto chegou: 08/11/2026. A data e o remetente do **original** ainda precisam ser confirmados.

| # | Identificador | Data (a confirmar no original) | Remetente (a confirmar no original) | Assunto | Decisões tratadas | Registro no repositório | Arquivo original arquivado |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | R6–R8 | 08/11/2026 | Prof. Dr. Arlino Henrique Magalhães de Araújo | Aprovação de R6, R7, R8 e dos critérios de elegibilidade | Ativos, horizonte, alvo, datas, reestimação, estratégia, custos, caixa, critérios 1 a 5 e condições de abertura | `decisoes_orientador.md`, entrada "Aprovação de R6, R7, R8…" | [inserir caminho] |
| 2 | N1–N5 | 08/11/2026 | idem | Nota metodológica do teste estatístico | Amostra fixada antes, limiar estrito, tolerância, ressalva inferencial, Clark-West só diagnóstico | Entrada "Nota metodológica do teste estatístico" | [inserir caminho] |
| 3 | Snapshot | 08/11/2026 | idem | Manifestação sobre o snapshot `snap-20261108-01` | Política conservadora sem fonte verificável, árvore alterada aceita como desvio, embargo confirmado, autorizações | Entrada "Manifestação sobre o snapshot…" | [inserir caminho] |
| 4 | P1 | 08/11/2026 | idem | Tratamento das ocorrências de integridade | Substituição pontual pela B3 na visão derivada, condições e autorização do desenvolvimento oficial da v1 | Entrada "P1 — Tratamento das ocorrências…" | [inserir caminho] |
| 5 | D1 | 08/11/2026 | idem | Encerramento do piloto v1 | Encerramento por não elegibilidade, sem avaliação final; redação do resultado; reserva do período final | Entrada "D1 — Encerramento do piloto preditivo v1" | [inserir caminho] |
| 6 | V2 | 08/11/2026 | idem | Autorização do piloto v2 | V2-1 a V2-7. **O texto recebido chegou interrompido na última frase**; a conclusão foi confirmada na íntegra na mensagem 7 | Entrada "V2 — Autorização do piloto preditivo v2" | [inserir caminho] |
| 7 | V2-conf | 08/11/2026 | idem | Confirmação das decisões V2-1 a V2-7 | Oito condições, autorizações, conclusão completa | Mesma entrada, parágrafo "Confirmação" | [inserir caminho] |
| 8 | DV2 | 08/11/2026 | idem | Encerramento da v2 sem abertura final | VALE3 pela V2-7; PETR4 sem progressão; situação de cada elemento; diagnóstico exploratório; continuidade | Entrada "DV2 — Encerramento da v2 sem abertura final" | [inserir caminho] |

## Camada de linguagem v1.0-experimental (DL1)

Mensagens arquivadas pelo autor em 29/11/2026. Os arquivos ficam fora do Git, e o SHA-256 permite conferir depois que o original não mudou. O desenvolvedor conferiu que os dois arquivos são PDFs completos, sem ler nem reproduzir o texto. A data e o remetente do original são confirmados pelo autor.

| # | Identificador | Data | Remetente | Assunto | Registro no repositório | Arquivo original arquivado | SHA-256 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 9 | DL1-N | 09/11/2026 | Prof. Dr. Arlino Henrique Magalhães de Araújo | Aceite do conjunto de casos da fase 1 (`6080cc05…`), com as quatro escolhas e as duas limitações conhecidas | `decisoes_orientador.md`, entrada "DL1-N — Conjunto de casos aceito" | `Documentos/argos_backup/mensagens_orientador/2026-11-09_DL1-N.pdf` | `e2a2797be05d0137f808a24e1ba9fbb6c50cbb4871f2be2c072ccc58ee4f2210` |
| 10 | DL1-O | 09/11/2026 | idem | Conjunto corrigido (`18e5eeee…`), template congelado e A05 montado | `decisoes_orientador.md`, entrada "DL1-O — Conjunto corrigido, template congelado e A05 montado" | `Documentos/argos_backup/mensagens_orientador/2026-11-09_DL1-O.pdf` | `b37321b5d4c4bf529cfb1964ac6ed892d2f431115972d9f4e08b600dfd060add` |

## Mensagens sem entrada própria (autoria a confirmar)

Durante a mesma série, chegaram ao desenvolvedor outros textos colados: revisões e autorizações intermediárias que não têm entrada própria em `decisoes_orientador.md`. Se forem do orientador, devem ser arquivadas também. Se forem de outra pessoa, isso deve ser registrado.

| # | Momento na série | Assunto | Remetente | Arquivo original arquivado |
| --- | --- | --- | --- | --- |
| a | Antes da R6 | Revisão do plano de reformulação (N07, piloto reduzido, separação científico × operacional e outros pontos) | [confirmar] | [inserir caminho] |
| b | Antes da R6 | Revisão da minuta do protocolo do piloto (alinhamento alvo × execução, reestimação, embargo e expurgo, OHLC, caixa, custos, DM e outros pontos) | [confirmar] | [inserir caminho] |
| c | Depois da implementação, antes da coleta | Revisão da implementação (conferência OHLC em bases comparáveis, interpretação do `alpha`, consequência de 3 de 8, embargo e triagem) | [confirmar] | [inserir caminho] |
| d | Antes da coleta | Autorização da coleta oficial (congelar o snapshot, conferências, não sobrescrever) | [confirmar] | [inserir caminho] |
| e | Depois da DV2 | Autorização da correção documental que distingue a referência sem variáveis do critério 6 (commit `c1188a0`) | [confirmar] | [inserir caminho] |

## Situação

- **Corpo das mensagens:** a inserir manualmente pelo autor do projeto, a partir dos originais.
- **Pendências anteriores à linha preditiva:** as mensagens de 10/10, 11/10, 12/10, 24/10 e 25/10/2026 também estão como "arquivar o texto original" em `decisoes_orientador.md`, mas ficam fora deste índice, que cobre da R6 à DV2.
