# Metodologia de Cálculo — Argos

**Atualizado em:** 10/10/2026 (Plano 2, blocos 1 a 6) · Módulos: `core/analyzer.py`, `core/returns_utils.py`, `core/seasonality.py`, `core/trend.py`, `core/indicators.py`, `core/indicators_extra.py`, `core/risk_metrics.py`, `core/comparison.py`, `core/simulation.py`, `core/features.py`

Este documento descreve **o que cada número significa e como é calculado**. Os parâmetros que o usuário pode alterar estão indicados. Os dados de entrada e seu tratamento estão em `docs/fontes_e_tratamento_de_dados.md`.

> **Aviso.** Todos os resultados descrevem o comportamento histórico dos dados no período e na frequência escolhidos. Não são previsões, não são recomendação de compra ou venda e não consideram o perfil de quem usa a ferramenta.

---

## 1. Notação e convenções

| Símbolo | Significado |
| --- | --- |
| `C_t` (ou `V_t`) | Preço de fechamento do período `t` (coluna `Value`) |
| `r_t` | Retorno simples: `r_t = V_t / V_{t-1} − 1` |
| `k` | Fator de anualização: 252 (diário), 52 (semanal), 12 (mensal), 2 (semestral), 1 (anual) |
| `N` | Janela do indicador, em períodos da frequência escolhida |

**Unidades.** `analyzer.py` e `seasonality.py` trabalham em **percentual** (5,0 = 5%); `risk_metrics.py`, `comparison.py`, `simulation.py` e `trend.py` em **decimal** (0,05 = 5%). A conversão para texto ocorre somente na interface.

**Retorno simples e lacunas de calendário.** Todo retorno percentual é calculado por `simple_returns(x) = x / x.shift(1) − 1` (`core/returns_utils.py`). Um valor ausente produz retorno **vazio** (NaN) naquele ponto e no seguinte; ele **não** é preenchido com o valor anterior. Essa fórmula não depende do parâmetro `fill_method` do pandas, cujo comportamento padrão mudou entre as versões 2.x e 3.x (a versão 2.x preenchia lacunas; a 3.x não). Testes em `tests/test_returns_gap.py`.

**Sem informação futura.** Cada indicador, em cada data `t`, usa apenas dados até `t`. Isso é verificado por testes automatizados.

**Validação por valores de referência independentes** (decisão do orientador, 29/11/2026). `tests/test_valores_referencia.py` confere SMA, EMA, MACD, RSI de Wilder, Bandas de Bollinger, retorno total e médio, volatilidade anualizada, drawdown e Sharpe de duas formas, sem usar o código conferido:
- **casos calculados à mão:** por exemplo, a EMA de 3 sobre 1 a 5 vale 1; 1,5; 2,25; 3,125; 4,0625, e o drawdown de 100, 120, 90, 130, 65 vale 0; 0; −25%; 0; −50%;
- **implementações de referência em Python puro**, sem pandas, escritas a partir da definição de cada indicador e comparadas com o `core/` numa série de 120 preços, com tolerância de 10⁻⁹.

---

## 2. Retorno e estatísticas da análise individual (`analyzer.py`)

| Medida | Definição | Unidade |
| --- | --- | --- |
| Primeiro / último valor | Primeiro e último `Value` do período agregado | Unidade do ativo |
| Variação percentual (`Pct_Change`) | `(V_t / V_{t-1} − 1) × 100` | % |
| Retorno total | `(V_último / V_primeiro − 1) × 100`. Se o primeiro valor for zero ou ausente, o resultado é vazio | % |
| Períodos analisados | Número de observações do período agregado | contagem |

**Retorno acumulado.** O retorno total é a valorização acumulada entre o início e o fim do período. É diferente do retorno de cada período, exibido no gráfico de variação percentual.

**Volatilidade mensal anualizada (Análise Individual).** Para cada mês do calendário, calcula-se o desvio-padrão amostral (`ddof = 1`) dos retornos diários do mês e multiplica-se por `√252 × 100`. Meses com uma única observação não têm desvio-padrão e ficam de fora. Barras acima do percentil 95 da série são destacadas.

**Matriz de retorno mensal (mapa de calor).** Para cada mês, `retorno = último valor do mês / último valor do mês anterior − 1`, em %. Usa o último fechamento de cada mês, **independentemente da frequência escolhida**: desde 03/12/2026 a seção sazonal é calculada sempre sobre os **fechamentos diários** do período carregado (`seasonal_source` em `core/seasonality.py`), e qualquer frequência produz o mesmo resultado. Antes, a série semanal mudava o mapa, porque a semana que cruza a virada do mês ficava no mês do último pregão (roteiro de conferência, S03). Ficam vazios: o primeiro mês da série, meses sem dados e o mês seguinte a uma lacuna.

**Média por mês do calendário.** Média, por mês (janeiro a dezembro), dos retornos mensais da matriz. Com poucos anos de histórico, a média é instável e não indica padrão que se repetirá.

---

## 2.1 Sazonalidade por anos, meses e janela de retorno (`seasonality.py`)

Todas as funções trabalham em **percentual** e usam o **último fechamento de cada mês** (independente da frequência escolhida), como a matriz de retorno mensal da seção 2. A Análise Individual (mapa, médias por mês, "Explorar anos e meses" e explicação assistida dos dois gráficos sazonais) e as abas Sazonalidade e Tendência da Comparação recebem os fechamentos diários, já cortados no período comum quando essa opção está ligada.

| Medida | Definição |
| --- | --- |
| Média por mês do calendário | Média, nos anos disponíveis, do retorno daquele mês. É a visão padrão ("todos os anos") |
| Média do recorte | A mesma média, restrita aos anos escolhidos pelo usuário (só na Análise Individual) |
| Diferença | `média do recorte − média de todos os anos`, em **pontos percentuais** |
| Mediana | Mediana dos retornos do mês (N par: média dos dois valores centrais), nos anos considerados |
| Anos positivos (%) | `anos com retorno > 0 / anos com dado × 100`. Retorno exatamente zero **não** conta como positivo |
| N | Número de anos com dado naquele mês. Sempre exibido; mediana e % de anos positivos usam o mesmo N |
| Janela de retorno | `P(fechamento do mês de saída) / P(fechamento do mês de entrada) − 1`, por ano |

Regras da janela:

- **Setembro → outubro** é o fechamento de setembro até o de outubro, isto é, o **retorno de outubro**. Janelas mais longas são **compostas**, `(1+r₁)(1+r₂)(1+r₃) − 1`, nunca somadas (exemplo de teste: +10%, −10% e +20% compõem +18,8%, e não +20%).
- **Virada de ano** (entrada em novembro, saída em fevereiro): a saída pertence ao ano seguinte; o rótulo é o **ano da entrada**.
- **Dados ausentes:** se um dos dois fechamentos não existe, o ano fica fora da média e do N. Não há interpolação. Fechamento menor ou igual a zero também exclui o ano.
- **Mês em andamento:** o mês do calendário corrente não entra nas médias nem nas janelas, porque ainda não está completo. Ele continua visível no mapa de calor.
- Meses de entrada e de saída devem ser diferentes.

A média histórica representa o comportamento agregado dos anos disponíveis; um ano específico pode divergir significativamente dela, e a sazonalidade é evidência histórica descritiva, não padrão determinístico (texto obrigatório exibido na interface).

### 2.1.1 Números enviados à explicação assistida da sazonalidade (desde 02/12/2026)

Só no modo experimental restrito. Os números que o modelo de linguagem recebe nos dois gráficos de "Padrões Sazonais" são calculados por `experiments/llm_v1_exp/tela.py`, com as mesmas funções dos casos validados (`medias.sazonalidade`, `medias.frequencia` e `conjunto._contexto_media`):

| Medida | Definição |
| --- | --- |
| Retorno mensal | O mesmo do mapa de calor: último fechamento do mês sobre o do mês anterior, menos 1. Meses sem dados e o mês seguinte a eles ficam de fora; o mês em andamento não entra. Por isso, a média citada é a mesma da barra do gráfico |
| Mês elegível | Mês do calendário com **pelo menos 8 anos** de retorno no período (regra dos casos validados, mantida pelo orientador em 02/12/2026). Com menos de 2 meses elegíveis, a explicação não é gerada; meses fora da regra são informados na caixa |
| Mês de maior e de menor média | Entre os elegíveis; em empate, o de menor desvio-padrão e, persistindo, o mais cedo no calendário. Para cada um: média, mediana, mínimo, máximo, desvio-padrão entre os anos (ddof = 1), anos positivos e anos na amostra |
| Retorno anual | Último fechamento de dezembro sobre o do dezembro anterior, menos 1, só para anos consecutivos com dezembro completo |
| Frequência histórica | Proporção de meses positivos, proporção de anos positivos e desvio-padrão do retorno anual. Exige um mês elegível e pelo menos 2 retornos anuais |

Na base do piloto (PETR4.SA e VALE3.SA, até 30/12/2021), os contextos de maior e de menor média são idênticos aos casos validados M01, M02, M05 e M06 (teste em `tests/test_llm_sazonalidade_tela.py`).

---

## 2.2 Alertas de qualidade dos dados (`data_quality.py`)

Item A4 do plano de ampliação, aprovado em 24/10/2026. Os alertas sinalizam situações que **merecem atenção antes da interpretação**. Eles **não concluem** que há erro, fraude ou manipulação: o mesmo sinal pode vir de um evento real, de um ajuste não aplicado pela fonte ou de falha no registro.

- **Onde aparecem:**
  - nas quatro páginas de ativo único, em um quadro "Atenção aos dados" abaixo do resumo de disponibilidade e na linha "Verificações de qualidade" dos detalhes do processamento;
  - na Comparação, em um quadro agrupado por ativo.
- **Quais dados:** a série **diária** baixada, antes da agregação pela frequência e, na Comparação, antes do recorte para o período comum.

| Verificação | Regra | Nível |
| --- | --- | --- |
| Mudança de patamar que se desfaz | Salto atípico (linha abaixo) que, em até 5 observações, desfaz pelo menos 75% do movimento: a distância para o nível anterior fica abaixo de 25% do tamanho do salto. O movimento de volta não é contado de novo | Aviso |
| Variação diária atípica | Variação diária, em módulo, acima do limiar do tipo de série **e** de pelo menos 8 desvios típicos do próprio ativo, em escore robusto: (r − mediana) / (1,4826 × MAD) | Informação |
| Preço sem variação | Fechamento idêntico em pelo menos 10 observações seguidas (5 para criptomoedas, negociadas todos os dias) | Informação |
| Dias sem volume | Mais de 20% dos dias com volume zero ou ausente. **Só para séries em que o volume se aplica**: não vale para índices, taxas de juros, câmbio e VIX | Informação |
| Intervalo sem dados | Mais de 15 dias corridos entre duas observações diárias. O Ano-Novo chinês chega a cerca de 11 dias | Informação |
| Histórico curto | Menos de 3 anos de dados, quando a série começa depois do início pedido (o ativo não tem mais dados na fonte) | Informação |

Limiares de variação diária por tipo de série, identificado pelo ticker (vale também para "Digitar ticker"):

| Tipo | Identificação | Limiar |
| --- | --- | ---: |
| Ações, ETFs, FIIs e REITs | demais tickers | 25% |
| Criptomoedas | sufixo `-USD` | 50% |
| Commodities (futuros) | sufixo `=F` | 30% |
| Índices | prefixo `^` ou sufixo `.SS` | 15% |
| Índice de volatilidade | `^VIX` | 100% |
| Câmbio | sufixo `=X` | 10% |
| Taxas de juros | `^IRX`, `^FVX`, `^TNX`, `^TYX` | não verificadas: perto de zero, variações percentuais enormes são normais |

**Calibração (24/10/2026).** Os limiares são **heurísticas iniciais**, ajustadas sobre os 120 ativos do catálogo com 5 anos de dados diários do Yahoo Finance. Resultado: 13 dos 120 ativos recebem algum alerta, sendo 2 avisos.

- **XPML11.SA, aviso.** O preço foi de cerca de R$ 110 para R$ 1,07 em 14/01/2026 e voltou a cerca de R$ 110 em 19/01/2026, com volume cerca de 100 vezes maior nesses dias.
- **NG=F, aviso.** Alta de 46% em 27/01/2022, desfeita no dia seguinte, no vencimento do contrato.
- **Informações:**
  - variações atípicas em XRP, ADA, TRX, META, BABA, Samsung, SK hynix, Alibaba HK, prata e gás natural;
  - preço repetido no USDCNY (câmbio administrado);
  - dias sem volume na platina.
- **Fora do catálogo:**
  - DHN-USD recebe aviso e duas informações;
  - HYPE recebe histórico curto.
- **Ajuste feito na calibração.** A primeira versão tratava como "descontinuidade" qualquer retorno a até 20% do nível anterior. Isso marcava como descontinuidade a alta de cerca de 27–30% de Samsung e SK hynix em 31/07/2026, que só foi corrigida em parte. A regra passou a exigir que o preço desfaça pelo menos 75% do movimento.

**Limitações.**

- Os alertas não substituem a verificação em outra fonte nem explicam a causa do evento.
- Os limiares podem gerar alertas para eventos reais relevantes, como resultados e notícias. O texto informa essa possibilidade.
- Ativos fora dos padrões de ticker acima recebem os limiares de ações.
- Os alertas não corrigem nem removem dados: as análises continuam usando a série como a fonte a entrega.

---

## 2.3 Variação por prazo (`trailing_returns.py`)

Item A1 do plano de ampliação, aprovado em 24/10/2026. A tabela fica na Análise Individual, logo depois de "Visão Geral do Ativo".

- **Prazos.** 1, 3 e 6 meses, "Neste ano" e 1, 2, 3, 5 e 10 anos, todos até a última observação disponível.
- **Base, explícita na tela.** É o **período carregado na barra lateral**, com os **fechamentos diários**. A tabela não baixa um histórico mais longo: prazos maiores que a base aparecem como "—" e o texto orienta a ampliar o período. O cartão "Retorno Total" usa os valores agregados pela frequência escolhida, e a nota da tabela avisa que os dois números podem diferir.
- **Data-alvo do início.**
  - Nas janelas comuns, é a data da última observação menos o prazo, pelo calendário: 23/10/2026 − 5 anos = 23/10/2021.
  - Em "Neste ano", é 31/12 do ano anterior.
- **Valor inicial.** É o último fechamento na data-alvo ou antes dela.
  - Se a base começa depois da data-alvo, mas até 31 dias depois (7 dias para janelas menores que 1 ano), usa o primeiro fechamento disponível e marca a data com **\***, de "início ajustado".
  - Os atalhos de período (na barra lateral até 10/12/2026; desde então na faixa no topo da página) começam no mesmo dia de hoje, N anos atrás (desde 03/12/2026; antes, no primeiro dia do mês seguinte, o que deixava quase um mês de fora). A tolerância de 31 dias cobre o início em fim de semana ou feriado e períodos personalizados próximos da data-alvo.
  - Fora da tolerância, a janela fica indisponível ("—").
- **Variação acumulada.** `valor final / valor inicial − 1`.
- **Taxa equivalente ao ano.**
  - Só para prazos de 1 ano ou mais, calculada como `(1 + variação acumulada)^(1/anos) − 1`.
  - "Anos" é o prazo efetivo em anos de calendário completos mais a fração restante em `dias / 365,25`.
  - Uma janela de exatamente 1 ano tem taxa igual à variação acumulada. Em prazos menores, a coluna mostra "não se aplica", porque anualizar meses amplia oscilações de curto prazo.
- **Taxas de juros** (`^IRX`, `^FVX`, `^TNX`, `^TYX`). A tabela não é exibida, porque a variação percentual do nível da taxa não equivale ao retorno de um título.

**Limitações.**

- Só preço de fechamento: sem dividendos, custos, impostos ou inflação. Por isso, os números diferem de plataformas que usam preço ajustado por proventos.
- A taxa equivalente ao ano é uma média geométrica do prazo e não descreve o caminho: anos muito diferentes podem produzir a mesma taxa.
- Com o "início ajustado", o prazo efetivo é um pouco menor que o rótulo. A data real fica visível na coluna "Início".

---

## 2.4 Maiores altas e quedas (`extreme_moves.py`)

Item A8 do plano de ampliação, aprovado em 24/10/2026. O bloco fica na Análise Individual, logo depois do gráfico "Variação Percentual".

- **Série usada.** A mesma série do gráfico, na **frequência escolhida**. Cada variação é `fechamento do período / fechamento do período anterior − 1`. A primeira observação não tem variação.
- **Extremos.** As 5 maiores variações positivas e as 5 maiores negativas. Cada linha traz:
  - o rótulo do período ("23/10/2026", "semana até 23/10/2026", "out/2026", "2º sem. 2026" ou "2026");
  - as duas datas e os dois fechamentos comparados.

  Em empate, a ordem é a cronológica. Variações nulas não entram em nenhuma das listas.
- **Contagem.** Mostra quantas variações foram positivas, negativas e nulas, e a proporção de positivas.
- **Período em andamento.** O último período recebe a marca "(em andamento)" quando o fim do calendário dele, obtido por `data_processor.period_end`, fica mais de 4 dias corridos depois da última observação diária. Na frequência semanal o limite é 3 dias, porque a semana termina no domingo e o último pregão normal é sexta-feira. Na frequência diária não há marca.
- **O que o bloco não faz.** Não calcula quanto esses períodos contribuíram para o resultado total, nem afirma que poucos períodos explicam a maior parte dele. A nota da tela diz isso explicitamente. Essa contribuição exigiria uma análise própria.
- **Taxas de juros** (`^IRX`, `^FVX`, `^TNX`, `^TYX`). O bloco não é exibido, pela mesma razão da seção 2.3.

**Limitações.**

- Só preço de fechamento, sem ajuste por proventos: quedas em datas ex-proventos podem aparecer entre as maiores.
- Os extremos dependem da frequência e do período carregado. Mudar qualquer um deles muda a lista.
- Variações de um período em andamento não se comparam diretamente às de períodos completos. A marca existe para isso.

---

## 2.5 Comparação com uma referência (`benchmark.py`)

Item A2 do plano de ampliação, aprovado em 24/10/2026. O bloco fica na Análise Individual, logo depois do gráfico "Evolução Temporal". A referência serve **só de contexto**: não é meta, e não há beta, regressão nem detecção de cruzamentos. A decisão N07 continua valendo.

- **Referências disponíveis**, todas do catálogo: Ibovespa (`^BVSP`), S&P 500 (`^GSPC`), Bitcoin (`BTC-USD`) e Ouro, contrato futuro (`GC=F`).
- **Sugestão automática.** A tela mostra o motivo de cada sugestão.

| Ativo | Referência sugerida | Motivo exibido |
| --- | --- | --- |
| Ações Brasil e ETFs de ações da B3 | Ibovespa | Principal índice de ações da B3 |
| `IVVB11.SA` | S&P 500 | ETF que acompanha o S&P 500, em reais |
| Ações dos EUA, ETFs de ações e REITs com mercado "EUA" | S&P 500 | Reúne 500 grandes empresas dos EUA |
| Criptomoedas (inclusive digitadas, sufixo `-USD`) e `HASH11.SA` | Bitcoin | Maior criptomoeda por capitalização |
| `GOLD11.SA` | Ouro (`GC=F`) | Acompanha o preço do ouro |
| FIIs | **Nenhuma** | Não há índice de FIIs (IFIX) na fonte: `IFIX.SA` retorna uma única observação (24/10/2026), e o Ibovespa, de ações, não representaria bem esse mercado |
| Europa, Ásia, ETFs globais e de renda fixa, índices, câmbio, futuros, taxas e tickers digitados fora desses casos | **Nenhuma** | Sem referência adequada no catálogo. O parecer prefere não mostrar a forçar uma escolha pouco representativa |

- **Escolha do usuário.** Uma lista permite trocar a referência ou **desativar** a comparação ("Nenhuma"). A sugestão aparece marcada como "sugerida". O próprio ativo nunca aparece como referência de si mesmo.
- **Alinhamento.** As duas séries usam o período carregado e a frequência escolhida, e a comparação considera **só as datas comuns**.
  - Na frequência diária, alinha pela data.
  - Nas agregadas, alinha pelo fim do período (`PeriodEnd`), porque o último pregão de cada mercado pode cair em dias diferentes. A data exibida é a do último pregão do ativo no período.
  - As duas séries recebem Base 100 na primeira data comum.
- **Texto.** "Entre [data] e [data] (datas comuns aos dois), o ativo variou X% e a referência, Y%". O texto não diz que um "superou" o outro.
- **Avisos automáticos.**
  - índice em pontos: a Base 100 compara só a variação percentual;
  - moedas diferentes ou índice de empresas cotadas em outra moeda: parte da diferença pode vir do câmbio. Exemplos: `IVVB11` × S&P 500, `HASH11` × Bitcoin, `GOLD11` × ouro;
  - na frequência diária, criptomoeda comparada com ativo de bolsa: o calendário é diferente e só entram as datas comuns;
  - frequência semestral ou anual: poucos pontos de comparação.
- **Falta de dados da referência.** Se não houver dados da referência em datas comuns, a tela informa e não exibe o gráfico. É o caso do modo de demonstração quando a referência não está no pacote salvo.
- **Explicação assistida.** O bloco usa só o roteiro fixo "Como ler este gráfico" (`referencia_base100`). O contexto enviado à LLM não foi alterado, conforme o parecer.

**Limitações.**

- A Base 100 depende da data inicial: começar em outro dia muda o desenho.
- Nenhuma referência representa perfeitamente todos os ativos da categoria.
- Os valores consideram só o preço de fechamento, sem dividendos.

---

## 3. Indicadores técnicos (`indicators.py`, `indicators_extra.py`)

Os indicadores são **transformações matemáticas do histórico**. O Argos os usa para descrever tendência, momentum e dispersão, e **não** os converte em sinais de compra ou venda. As descrições exibidas na interface vêm de `core/indicator_docs.py`.

| Indicador | Categoria | Fórmula | Parâmetros (padrão) |
| --- | --- | --- | --- |
| SMA | Tendência | `SMA_t = (C_t + C_{t-1} + … + C_{t-N+1}) / N` | curta 50, longa 200 (padrão da página desde 02/12/2026; antes, 20 e 50) |
| EMA | Tendência | `EMA_t = α·C_t + (1 − α)·EMA_{t-1}`, `α = 2/(N+1)` | curta 12, longa 26 |
| Bandas de Bollinger | Volatilidade | Central = `SMA_N`; bandas = `SMA_N ± k·s_N`, com `s_N` desvio-padrão **amostral** (`ddof = 1`) | janela 20, `k` = 2,0 |
| RSI | Momentum | `RSI = 100 − 100/(1 + RS)`, `RS` = média de ganhos / média de perdas, ambas com suavização de Wilder (`α = 1/N`) | janela 14; níveis 30 e 70 |
| MACD | Momentum | `MACD = EMA_curta − EMA_longa`; `Sinal = EMA_9(MACD)`; `Histograma = MACD − Sinal` | EMAs 12 e 26 (usa os controles de EMA da página); sinal 9 |
| ATR | Volatilidade | `TR_t = max(H−L, |H−C_{t-1}|, |L−C_{t-1}|)`; `ATR_t` = suavização de Wilder (`α = 1/N`) de `TR` | janela 14 |
| Volatilidade móvel | Volatilidade | `Vol_t = desvio-padrão(r_{t-N+1..t}) × √k`, `r` = retorno simples (fração) | janela 20; `k` conforme a frequência |
| Volume | Volume | Soma das quantidades negociadas no período agregado | — |

**Decisões de implementação (confirmadas pelo orientador em 29/11/2026):**

- **RSI de Wilder** (padrão clássico), com média inicializada no primeiro valor; por isso os primeiros pontos podem diferir de outras plataformas. Medida nos testes de referência: comparado ao Wilder com a média inicial pela média simples das N primeiras variações, a diferença chega a cerca de 2,5 pontos nas primeiras dezenas de observações e cai abaixo de 0,01 ponto ao fim de 120.
- **Bollinger com `ddof = 1`** (desvio-padrão amostral, correto para amostras finitas). Algumas plataformas usam `ddof = 0`.
- **RSI de série sem variação** é indefinido (vazio), e não 50 nem 100. Convenção confirmada pelo orientador em 29/11/2026: sem variação não há ganho nem perda, o denominador zera, e devolver um número seria artificial.
- **ATR** e **volatilidade móvel** só aparecem depois de completada a janela (`min_periods = N`). No primeiro período, `TR = H − L`, pois não há fechamento anterior.
- **Aquecimento.** Os primeiros valores de EMAs e MACD dependem do ponto inicial da série e são menos confiáveis.
- A janela mínima de ATR e volatilidade móvel é 2; valores menores levantam erro.

**Limitações gerais.** Os parâmetros são convenções ajustáveis e os resultados mudam com eles; cruzamentos, faixas e níveis de referência descrevem o passado e **não** indicam resultado futuro; em frequência semanal ou mensal há menos observações, o que torna janelas longas menos estáveis.

**Camada de features (`features.py`).** Separada da visualização e da geração de sinais, reúne as variáveis que poderão alimentar modelos futuros. Cada indicador documentado informa se é candidato a feature (`feature_candidate`); o volume, por exemplo, não é. A ata prevê variáveis defasadas e a verificação de que nenhuma usa informação posterior ao instante `t`.

---

## 4. Métricas de risco e retorno (`risk_metrics.py`)

Todas são calculadas sobre a série `Value` da frequência escolhida, em formato **decimal**.

| Métrica | Definição | Leitura (descritiva) |
| --- | --- | --- |
| Retorno total | `V_último / V_primeiro − 1` | Valorização acumulada no período |
| Retorno médio | Média aritmética dos retornos simples `r_t` | Retorno típico por período; não é o retorno composto |
| Volatilidade anualizada | `desvio-padrão(r_t, ddof=1) × √k` | Dispersão histórica dos retornos; maior valor indica maior oscilação, sem dizer se o ativo é bom ou ruim |
| Percentual de períodos positivos | `proporção de r_t > 0` (retorno zero não conta como positivo) | Frequência de ganhos; não mede o tamanho de ganhos e perdas |
| Pico acumulado | `Running_Peak_t = max(V_1, …, V_t)` | Maior valor já alcançado até `t` |
| Drawdown | `Drawdown_t = V_t / Running_Peak_t − 1` (sempre ≤ 0) | Queda em relação ao maior pico anterior |
| Drawdown máximo | Menor valor da série de drawdown | Maior perda observada entre um pico e o fundo seguinte |
| Data do pior drawdown | Data do menor drawdown (a primeira, em caso de empate) | Data do **fundo** da queda, não a do pico |
| Índice de Sharpe | Ver abaixo | Relação histórica entre retorno excedente e risco |

**Índice de Sharpe anualizado.**

```text
taxa_periódica = (1 + taxa_livre_de_risco_anual) ^ (1/k) − 1
excesso_t      = r_t − taxa_periódica
Sharpe         = média(excesso) / desvio-padrão(excesso, ddof=1) × √k
```

- **Convenção do projeto: taxa livre de risco de 0% ao ano** (confirmada pelo orientador em 29/11/2026). É simples, comum em comparações relativas entre ativos e evita depender de uma taxa externa. Com 0%, o excesso de cada período é o próprio retorno.
- **0% é a convenção base, não uma taxa fixa** (decisão complementar de 29/11/2026). A página Configurações, o Risco e Retorno e a Comparação permitem informar outra taxa, em % ao ano; nesse caso, o Sharpe muda.
- **A taxa efetivamente usada fica registrada no resultado e na exportação:**
  - na tela, em "Detalhes do processamento" do Risco e Retorno e na metodologia da Comparação, junto com o fator `k`;
  - nos arquivos, nos CSVs de métricas: "Baixar métricas e parâmetros em CSV", no Risco e Retorno, e "Baixar resumo comparativo em CSV", na Comparação. Os dois levam as colunas "Taxa livre de risco anual usada no Sharpe (%)" e "Fator de anualização". Desde 03/12/2026, os CSVs saem no formato do Excel em português: ponto e vírgula como separador, vírgula decimal e UTF-8 com BOM.
- O resultado é **vazio** quando há menos de 2 retornos ou quando o desvio-padrão é zero.
- Depende diretamente do período, da frequência, da taxa e do fator `k`; alterar qualquer um altera o resultado.

**Entradas inválidas.** `calculate_drawdown` e `build_risk_summary` exigem valores numéricos maiores que zero e levantam `ValueError` caso contrário. As páginas capturam o erro e explicam o motivo (por exemplo, o petróleo WTI fechou negativo em 20/04/2020).

**Volatilidade e retorno médio sem dados.** Sem retornos, ou com um só retorno, quando o desvio-padrão amostral não existe, as funções devolvem `NaN`, que a interface mostra como valor não calculável ("N/A" ou "—"). Até 29/11/2026, devolviam 0,0, o que sugeria ausência de variação; a troca é uma decisão do orientador. Uma série constante, com dois retornos ou mais, continua com volatilidade 0,0, porque a variação observada é de fato zero.

**Anualização.** O fator `√252` para dados diários (padrão de mercado) foi confirmado pelo orientador em 29/11/2026. O mesmo `k` vale para todas as classes de ativos. Para criptoativos, que negociam todos os dias, 365 poderia ser usado; o projeto mantém 252 por comparabilidade.

**Distribuição de retornos.** Histograma dos retornos por período em faixas de 5 pontos percentuais (de "abaixo de −30%" a "acima de 30%"). Descreve o passado, não projeta resultados.

### 4.1 Maiores quedas e tempo de recuperação (`drawdown_episodes.py`)

Item A7 do plano de ampliação, aprovado em 24/10/2026. Os **3 episódios mais profundos** do período aparecem na página Risco e Retorno como botões logo abaixo do gráfico de drawdown (até 19/11/2026, numa tabela): ao escolher um, o período do pico à recuperação é destacado no gráfico e as datas e durações aparecem numa ficha e nos tooltips.

- **Série usada.** A mesma do gráfico de drawdown: fechamentos na **frequência escolhida** (na faixa do topo da página desde 10/12/2026; antes, na barra lateral). Com frequência mensal, as datas são fechamentos mensais e as durações ficam com a resolução de um mês.
- **Episódio.**
  - Começa em um **pico**, o maior valor até então, quando o valor seguinte fica abaixo dele.
  - O **fundo** é o menor valor antes da recuperação; em caso de empate, vale a primeira data.
  - A **recuperação** é a primeira observação com valor **igual ou maior** que o do pico. Depois dela, um novo episódio só começa com nova queda.
- **Queda.** `valor no fundo / valor no pico − 1`, igual ao drawdown do fundo.
- **Durações, em dias corridos entre as datas das observações.**
  - do pico ao fundo;
  - do fundo à recuperação;
  - duração total, do pico à recuperação.

  A tela acrescenta uma aproximação em meses (dias / 30,44) ou anos (dias / 365,25) para facilitar a leitura. O número de períodos da frequência fica registrado em `Períodos em queda`.
- **Queda não recuperada.** Se o valor não volta ao pico até a última observação, a tela mostra "não recuperado até a última observação disponível". A duração total conta até essa última observação e **não há estimativa** de quando a recuperação ocorreria.

**Limitações.**

- O resultado depende da frequência: em fechamentos mensais, uma queda e recuperação dentro do mesmo mês não aparece.
- Os episódios usam só o preço de fechamento, sem dividendos, que em ativos com proventos altos encurtariam o tempo de recuperação do investimento.
- O período carregado corta episódios. Uma queda iniciada antes do início dos dados começa no primeiro pico disponível.

---

## 5. Comparação de ativos (`comparison.py`, `comparison_checks.py`)

- **Base 100.** Cada série é dividida pelo seu **primeiro valor válido** e multiplicada por 100. Exige primeiro valor maior que zero. Compara trajetórias, não preços, e **não incorpora variação cambial**.
- **Tabela de preços.** Junção externa por data (ou por fim de período, ver `docs/fontes_e_tratamento_de_dados.md`), de modo que ativos com calendários diferentes permanecem na mesma tabela.
- **Retornos e correlação.** Retornos simples de cada ativo; correlação de Pearson entre os retornos. A matriz exibida é triangular (sem diagonal nem pares repetidos). A correlação mede associação linear no período, **não causalidade** e não garante comportamento futuro.
- **Resumo comparativo.** Observações, primeiro e último valor, retorno total e retorno médio por ativo, somados às métricas de risco da seção 4.
- **Destaques.** "Maior/menor retorno acumulado no período analisado", "menor queda máxima observada" e "maior Sharpe no período analisado" **descrevem o período analisado**; não indicam qual ativo é melhor.
- **Sazonalidade comparada.** Média do retorno mensal de cada mês do calendário, por ativo, com todos os anos disponíveis de cada um (`compare_monthly_averages`). Sem recorte por anos na Comparação. Ativos com históricos de tamanhos diferentes têm N diferentes, sempre exibidos.
- **Períodos divergentes.** Quando os ativos têm históricos de tamanhos diferentes, as métricas de cada um valem para o período dele, a menos que a opção "Comparar apenas o período comum" esteja ativa.
- **Taxas de juros.** Variações de nível de taxa não equivalem a retornos de preço e vêm com nota explicativa.

---

### 5.1 Tendência histórica: retorno móvel e razão de desempenho (`trend.py`)

Em **decimal**. Só estes dois recursos: sem regressão de tendência e sem detecção automática de cruzamentos. Os rótulos dizem "tendência histórica", e a interface avisa que a tendência passada pode mudar.

| Medida | Definição |
| --- | --- |
| Fechamento mensal | Último valor de cada mês, em calendário mensal contínuo; mês sem dado e mês em andamento são vazios |
| Retorno móvel de `w` meses | `P_t / P_{t−w} − 1`, com `w` = 3, 6 ou 12. Antes de haver `w` meses de histórico, o valor é **vazio**, não zero. Base menor ou igual a zero também dá vazio |
| Base 100 comum | Para cada par de ativos, ambas as séries são recolocadas em 100 na **primeira data em que as duas têm dado** |
| Razão de desempenho | `I_A,t / I_B,t − 1`, com `I` em base 100 comum. Zero significa desempenho igual desde o início comum. Com mais de dois ativos, cada ativo é comparado com um ativo de referência escolhido pelo usuário |
| Diferença de retorno móvel | `retorno móvel de A − retorno móvel de B` (em decimal; 0,05 = 5 pontos percentuais) |

Cuidados: a janela fica visível no título; a razão acumulada **depende da data inicial**, e um cruzamento da linha por zero pode mudar se o período mudar; o retorno móvel é menos sensível ao ponto de partida e deve ser lido junto com a razão; os dados não permitem concluir que um ativo continuará acima do outro.


### 5.2 Panorama do catálogo (`panorama.py`)

Item A3 do plano de ampliação. Primeira versão, aprovada em 24/10/2026, na página "Panorama do Catálogo" (módulo 06).

**Consulta.**

- Um **grupo por vez**, só quando o usuário clica em "Gerar panorama".
- Os ativos do grupo são consultados um a um pelo cache de 1 hora do sistema, com barra de progresso e limite de 25 ativos por consulta. O maior grupo tem 22.
- Período: 1, 3 ou 5 anos, com os mesmos atalhos da barra lateral das outras páginas. Fechamentos diários.
- Na conferência, a primeira consulta das Ações Brasil (22 ativos) levou cerca de 10 s. Com o cache, cerca de 3 s.

**Métricas por ativo.** Calculadas sobre o trecho do período em que o ativo tem dados:

| Coluna | Cálculo |
| --- | --- |
| Variação no período | último fechamento / primeiro fechamento − 1 |
| Variação em 12 meses | janela de 1 ano até a última observação, com as regras da seção 2.3. Fica vazia se não houver 12 meses |
| Volatilidade anualizada | desvio-padrão dos retornos diários × √252 |
| Queda máxima | menor valor de `fechamento / máximo acumulado − 1` |
| Dados desde | primeira data disponível. Recebe **\*** quando começa mais de 10 dias depois do início pedido |
| Alertas de dados | quantidade de alertas de `core/data_quality.py` (seção 2.2) |

**Neutralidade, conforme o parecer.**

- **Ordem inicial por nome.** O usuário pode ordenar por qualquer coluna, em ordem crescente ou decrescente. Os valores vazios ficam sempre no fim.
- **Retorno sempre ao lado de risco.** Nenhuma linha é destacada, e a cor das variações indica só o sinal.
- **Aviso fixo no topo:** "A ordem da tabela não é uma recomendação".
- **Falhas parciais.** Ativo sem dados ou com falha na consulta fica com as métricas vazias ("—"), **nunca com zero**, e é listado em um aviso.
- **Taxas de juros** (`^IRX`, `^FVX`, `^TNX`, `^TYX`): sem variação, volatilidade nem queda, com nota explicativa.

**Limitações da primeira versão.**

- Os ativos com histórico menor têm métricas sobre um trecho mais curto, marcado com \*. Por isso, as linhas nem sempre são comparáveis entre si.
- Considera só o preço de fechamento, sem dividendos. Em fundos e ETFs que distribuem rendimentos, como FIIs e `BIL`, a variação de preço subestima o retorno total.
- Não há gráfico nem exportação. Esses recursos ficam para uma versão posterior, se mantida.
- Modo de demonstração: só os ativos do pacote salvo aparecem, e os demais grupos podem ficar vazios.

---

## 6. Simulação histórica de aportes (`simulation.py`)

Simulação **educacional**, com valor hipotético informado pelo usuário. Não usa o perfil, a renda nem os objetivos do usuário.

| Item | Regra |
| --- | --- |
| Preço usado | Fechamento do período (`Value`) |
| Aporte único | Todo o valor no primeiro preço da série |
| Aportes periódicos | Valor igual a cada `every` observações, começando na primeira |
| Comparação | O aporte único usa o **mesmo total investido** dos aportes periódicos |
| Quantidade | Frações são permitidas |
| Resultado | Total investido, valor final, resultado, retorno sobre o investido e menor retorno ao longo do caminho |
| Janelas históricas | Para cada data inicial possível, o resultado de um horizonte fixo; resumo com menor retorno histórico, mediana, maior retorno histórico e proporção de janelas positivas (rótulos descritivos; não há "melhor" nem "pior" janela) |
| Não simuláveis | `^IRX`, `^FVX`, `^TNX`, `^TYX`, `^VIX` (taxas e indicadores, não ativos negociáveis) |
| Não considerado | Dividendos, taxas, impostos, câmbio e inflação |

O resumo das janelas não classifica nenhuma como "boa" ou "ruim" para investir; apenas descreve o que ocorreu. O texto obrigatório no topo da página é `SIMULATION_MANDATORY_TEXT`, e as premissas (fechamento sem ajuste por dividendos, sem custos, taxas ou impostos, valores na moeda do ativo) vêm de `SIMULATION_ASSUMPTIONS` (`core/simulation_texts.py`). O aviso completo continua em `SIMULATION_DISCLAIMER`.

---

## 7. Hipóteses para futura previsão (rascunho para discussão com o orientador)

> Esta seção registra **hipóteses a testar**, não resultados. Nenhuma capacidade preditiva foi demonstrada.

O que o Argos faz hoje é descritivo. A ata de 06/10/2026 prevê, numa etapa posterior, avaliar se os indicadores técnicos servem como variáveis de entrada de modelos simples. Pontos já definidos pela ata:

- **Modelos:** começar por benchmarks e modelos simples (regressão, classificação, ARIMA, Random Forest) antes de redes neurais.
- **Alvos candidatos:** retorno futuro, direção do retorno ou volatilidade futura (a definir).
- **Horizontes candidatos:** próximo dia, próxima semana, próximo mês (a definir).
- **Validação:** temporal, com separação entre treino, validação e teste e avaliação fora da amostra.

Hipóteses de trabalho (formulação final depende da pergunta de pesquisa):

1. **H0:** os indicadores técnicos, em variáveis defasadas, não melhoram a previsão fora da amostra em relação a benchmarks simples (por exemplo, "repetir o último valor" ou média histórica).
2. **H1:** indicadores de volatilidade (ATR, volatilidade móvel) ajudam a prever volatilidade futura melhor do que indicadores de tendência ou momentum.
3. **H2:** diferenças de desempenho entre modelos só são relevantes se persistirem em vários ativos e períodos, após comparação com benchmarks adequados.

Regras que o projeto adota para não afirmar mais do que os dados permitem:

- Não afirmar capacidade preditiva sem teste fora da amostra.
- Não afirmar superioridade de um modelo sem comparação com benchmarks.
- Não interpretar acurácia estatística como rentabilidade; separar resultado estatístico de utilidade econômica.
- Registrar limitações e resultados negativos.

O protocolo de validação temporal e o relatório metodológico fazem parte da etapa de validação acadêmica (`docs/checklist_pendencias.md`, seção 14).

---

## 8. Os resultados históricos não são previsões

Retornos, volatilidade, drawdown, Sharpe, correlação, indicadores e simulações descrevem **como os preços se comportaram** nos dados baixados. Padrões passados não garantem repetição futura. A ferramenta não avalia renda, dívidas, objetivos nem tolerância individual a risco e não deve ser usada como consultoria de investimentos.