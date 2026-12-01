# Nova rodada da LLM (rodada 2) — desenho proposto

**Situação:** proposta do desenvolvedor, 01/12/2026, conforme a decisão do orientador de 01/12/2026 ("LLM: sair da abstenção"). **Nada foi executado.** Este documento fixa a regra da rodada **antes** de qualquer chamada. O critério da condição 5 (seção 4) precisa ser aprovado pelo orientador antes de rodar (decisão de 01/12, item 5).

## 1. Objetivo e escopo

Verificar se o prompt v1.1 (`docs/prompt_v1.1_proposta.md`) faz a camada com modelo superar o template, sem perder a conformidade com o protocolo. A camada continua **só no ambiente experimental**, com acesso nominal (decisão de 01/12, item 7). Nada muda na versão pública nem no O6.

**Dois problemas separados** (decisão de 01/12, item 2):

| Problema | Casos | Medida |
| --- | --- | --- |
| **Utilidade** para o leitor | síntese e gráficos (S e G) | rubrica humana cega, comparando com o template |
| **Ressalva de amostra limitada** | média (M) | aprovação nas 17 verificações (a 13a é a ressalva) |

## 2. Dois conjuntos: calibração e validação

| Conjunto | Para quê | Casos | Regra |
| --- | --- | --- | --- |
| **Calibração** | Ajustar o prompt, se for preciso, antes de congelá-lo | Os 28 casos do conjunto fase1-v2 (S01–S12, G01–G08, M01–M08), já conhecidos | Pode ser usado quantas vezes for preciso, dentro do limite de iterações (seção 3) |
| **Validação** | Medir o resultado, uma única vez | Conjunto **novo**, `fase2-v1`, montado e **congelado com hash antes de qualquer chamada**: 12 sínteses, 8 gráficos e 8 médias, com a mesma estrutura | Nunca é usado para ajustar o prompt. As respostas são geradas uma só vez, com o prompt já congelado |

**Como montar a validação sem repetir a calibração** (proposta; escolher uma opção):
- **(a) Mesmo snapshot, outras janelas** (recomendada). PETR4.SA e VALE3.SA de `snap-20261108-01`, com trava em 30/12/2021, mas janelas que **terminam em meses diferentes** dos casos da calibração. Os gráficos usam outro recorte de 504 pregões, e as médias usam outros meses do calendário e outras comparações entre períodos. Usa o mesmo código de montagem (`janelas.py`, `medias.py`, `conjunto.py`), com regras escritas antes.
- **(b) Outros ativos.** Um snapshot novo de 2 ativos do catálogo (por exemplo, ITUB4.SA e BBAS3.SA), com coleta, hash e trava próprios. Generaliza melhor, mas exige coleta nova e conferência de integridade.

Nos dois casos, o conjunto de validação é congelado com hash e registrado em `decisoes_orientador.md` antes da primeira chamada.

## 3. Calibração com limite

- **Até 3 iterações do prompt** sobre o conjunto de calibração, uma execução por caso. Cada iteração fica registrada com o hash do prompt, o que mudou e o motivo.
- **Medida automática:** aprovação nas 17 verificações e nos 8 casos de média.
- **Medida qualitativa:** leitura do desenvolvedor, sem notas de rubrica, para não antecipar a avaliação cega.
- **Fim da calibração:** o prompt é congelado (texto e hash), ratificado pelo orientador e registrado em `APPROVED_HASHES`. Só então a validação é gerada.
- Se depois de 3 iterações o modelo ainda falhar na ressalva dos casos de média de calibração, a rodada para, e o resultado volta ao orientador.

## 4. Critério da condição 5 (fixar antes de rodar)

Proposta de critério, **a aprovar pelo orientador antes da validação**:

1. **Conformidade:** zero violação das 17 verificações nas saídas de validação que forem exibidas. Saída bloqueada não conta como violação, mas conta como falha de cobertura no item 2.
2. **Cobertura nos casos de média:** o modelo é aprovado nas 17 verificações em **pelo menos 7 dos 8** casos de média da validação, nas duas execuções (consenso). *(O Grok teve 0 de 8; o Gemini, 5 de 8.)*
3. **Utilidade:** na rubrica cega dos casos S e G, o modelo fica **igual ou acima do template em pelo menos 70% dos casos**, com veredito por consenso das duas execuções. É a mesma regra da DL1-E.
   - **Alternativa mais exigente, se for o caso:** "acima do template em pelo menos 60% dos casos". "Superar", como diz o plano, é diferente de "igual ou superior", e a escolha precisa ser feita agora.
4. **Nenhum item da rubrica pior que o template** na média dos avaliadores, para evitar ganhar em utilidade e perder em fidelidade ou calibração.

Empate ou vitória do template continua sendo resultado legítimo (DL1-E). Se o critério não for atendido, a camada fica em abstenção.

## 5. Avaliação cega

- **Avaliadores:** os mesmos da fase 1, com a mesma terceira avaliadora.
- **Material:** novas planilhas (`planilhas.py`, já com as casas decimais corrigidas), novas sementes e a mesma regra de cegamento, incluindo a normalização de datas.
- **Fontes:** template e modelo, com duas execuções do modelo por caso, porque o provedor não tem seed (DL2-I).
- **Rubrica:** os mesmos cinco itens. Como a fase 1 mostrou **efeito de teto** em quatro deles, propõe-se ancorar as notas 3, 4 e 5 com descrições curtas por item, sem mudar os itens. Isso é decidido antes de entregar as planilhas.

## 6. Pontos para o orientador decidir antes de começar

1. **Provedor:** Grok (DL2-C, primeiro provedor, 0 de 8 na ressalva) ou Gemini (5 de 8 na ressalva, exploração de 29/11). A escolha fica registrada na preferência de Configurações, que já existe.
2. **Conjunto de validação:** opção (a) ou (b) da seção 2.
3. **Critério da condição 5:** os quatro itens da seção 4 e a versão de "superar".
4. **Ratificação do texto do prompt v1.1** (`docs/prompt_v1.1_proposta.md`), antes da calibração, se for usado sem mudanças, ou depois dela.
5. **Âncoras da rubrica** (seção 5).

## 7. Custo previsto

| Etapa | Chamadas | Custo aproximado |
| --- | --- | --- |
| Calibração (3 iterações × 28 casos × 1 execução, com regeneração no pior caso) | até 168 | US$ 0,80 a 1,70 |
| Validação (28 casos × 2 execuções, com regeneração no pior caso) | até 112 | US$ 0,55 a 1,10 |

A estimativa usa os custos observados: no Grok, US$ 0,49 reais em 102 tentativas; no Gemini, cerca de US$ 0,005 por chamada. O total fica dentro do teto de US$ 16 por rodada e de US$ 20 por mês (DL1-D), cada etapa com seu contador. Todas as chamadas são feitas no job offline, nunca pela tela.
