# Roteiro de aplicação da sessão

**Minuta.** Executar somente após o parecer favorável e sobre a versão congelada.

## Preparação (antes de cada sessão)

1. Computador com a tag congelada, `ARGOS_DEMO_MODE=true` e internet **desligada** (todos veem os mesmos dados).
2. Abrir o app na condição sorteada. **Com camada:** `$env:ARGOS_DEMO_MODE="true"; streamlit run app/main.py`. **Sem camada:** `$env:ARGOS_DEMO_MODE="true"; $env:ARGOS_EDU_LAYER="off"; streamlit run app/main.py`. Conferir que, na condição sem camada, não aparecem "O que significa?", "Como ler este gráfico" nem glossário, e que os avisos obrigatórios aparecem nas duas. Limpar a variável depois: `Remove-Item Env:ARGOS_EDU_LAYER`.
3. Imprimir: TCLE (2 vias), ficha de perfil, questionário, SUS/clareza, ficha de observação. Conferir o código do participante e a condição na lista de aleatorização.
4. Sala reservada, sem terceiros.

## Falas padronizadas (ler em voz alta)

**Abertura.** "Obrigado por vir. Estamos avaliando uma **ferramenta**, e não você. Não existe resposta que 'reprova'. Pode pausar, pular perguntas ou parar quando quiser. Vou ler com você o termo de consentimento."

**Contexto (etapa 3).** "O Argos mostra o **histórico** de preços de ativos financeiros em gráficos e números. Ele **não recomenda** comprar ou vender e **não prevê** o futuro. Vamos fazer cinco tarefas curtas, uma em cada página, e depois responder a algumas perguntas. Você pode olhar a tela enquanto responde."

## Tarefas guiadas (etapa 4)

| Tarefa | Página | Ativo e período (definir na versão congelada) | Instrução |
| --- | --- | --- | --- |
| T1 | Análise Individual | `[?]` | "Abra o mapa de calor e a média por mês. Explore por 3 minutos." → Q5, Q6 |
| T2 | Risco e Retorno | `[?]` | "Veja as métricas de retorno, volatilidade, drawdown e Sharpe." → Q1 a Q4 |
| T3 | Indicadores Técnicos | `[?]` | "Veja o RSI e as bandas de Bollinger." → Q7, Q8 |
| T4 | Comparação de Ativos | `[?]` | "Compare os dois ativos na razão de desempenho." → Q10 |
| T5 | Simulação de Aportes | `[?]` | "Faça a simulação com o valor já preenchido." → Q9 |

(As questões Q1 a Q10 estão em `instrumentos.md`; aplicar após cada tarefa, na ordem da tabela.)

**Ativo e período (decisão de 28/11/2026):** definidos antes da coleta, não na submissão, sobre a versão congelada, usando o exemplo-âncora da demonstração (por exemplo, o Bitcoin). O gabarito das questões é conceitual e não depende dos valores exibidos.

## Frases neutras permitidas ao pesquisador

- "Fique à vontade para explorar a tela."
- "Pode olhar a tela enquanto responde."
- "Não posso explicar o conteúdo agora; responda pelo que entendeu. Se não souber, marque 'Não sei'."
- "Quer fazer uma pausa?"

**Não** dizer o que um gráfico significa, não confirmar nem corrigir respostas, não comentar se a pessoa "está indo bem".

## Encerramento (etapa 6)

1. Perguntar o comentário aberto.
2. Entregar a **devolutiva**: o material educativo da versão completa (glossário e roteiros) e, se desejado, os resultados gerais quando disponíveis (oferecer contato **somente** em lista separada, com consentimento).
3. Agradecer. Guardar o TCLE assinado em pasta separada. Transcrever as respostas em até 24 horas para a planilha com o código.

## Se algo der errado

Falha técnica: anotar na ficha e reiniciar a tarefa. Desistência: registrar "desistiu" e manter os dados já dados apenas se o participante autorizar; senão, descartar a folha. Participante desconfortável: pausar e oferecer encerrar.