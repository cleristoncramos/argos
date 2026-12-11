# Roteiro de Conferência no Navegador — Argos

**Criado em:** 09/10/2026 · **Plano 2, Bloco 1 (tarefas 1.1 e 1.2)** · **Quem executa:** o autor do projeto · **Tempo estimado:** 45 a 60 minutos

**Finalidade:** conferir na interface o que foi entregue em 07/10/2026 e que está marcado `[~]` no `docs/checklist_pendencias.md`. Cada cenário tem um resultado esperado. Marque **OK** ou **Falhou** e anote o que viu. Quando o cenário passa, o item correspondente do checklist pode virar `[x]`.

---

## 0. Preparação

1. No PowerShell, na pasta do projeto, rode a aplicação com o ambiente virtual ativo (`streamlit run app/main.py`, ou o comando que você já usa).
2. Rode `python -m pytest` antes de começar e anote o resultado (esperado após o Bloco 1: **405 passando**, `core/` em 100%).
3. **Diagnóstico do pandas** (tarefa 1.3). Rode:

```powershell
python -c "import pandas as pd; print(pd.__version__); print(pd.Series([100, None, 121]).pct_change().tolist())"
```

| Resultado | Significado |
| --- | --- |
| Versão 3.x e `[nan, nan, nan]` | O `pct_change` já não preenche lacunas. O ajuste do Bloco 1 só protege contra mudança de versão |
| Versão 2.x e `[nan, 0.0, 0.21]` (pode vir com `FutureWarning`) | O pandas preenchia lacunas: antes do ajuste, uma lacuna virava retorno 0. O ajuste do Bloco 1 corrige isso |

Anote a versão: **3.0.5**, com `[nan, nan, nan]` (conferido em 03/12/2026)

---

## 1. Cenários

Registre o resultado em cada linha. "Esperado" descreve o comportamento correto; qualquer diferença deve ser anotada como **Falhou**, com o que apareceu.

**Nota (10/12/2026):** desde esta data, o período e a frequência ficam numa faixa no topo de cada página, e "Personalizado" corresponde a digitar as datas "De" e "Até" nessa faixa. Os cenários S04–S06 foram executados em 03/12/2026 com o período na barra lateral e reaplicados na faixa do topo em 10/12/2026 (BTC-USD, 1440 px), no app local e, depois da correção do S04, no Streamlit Cloud, com o mesmo resultado.

| ID | Página | Passos | Esperado | Resultado |
| --- | --- | --- | --- | --- |
| S01 | Análise Individual | `BTC-USD`, período de 5 anos, frequência **diária**. Clicar em analisar | A página carrega sem erro. O mapa de calor "Variação Mensal Histórica" aparece, com anos nas linhas e meses nas colunas; células sem dado ficam vazias. A legenda sob o gráfico descreve o cálculo | ☑ OK |
| S02 | Análise Individual | Mesmo ativo, frequência **mensal** | O mapa de calor continua coerente (mesma leitura de variação mensal) e sem erro | ☑ OK (mesmo mapa da frequência diária) |
| S03 | Análise Individual | Frequência **semanal** | Sem erro; mapa de calor presente | ☑ Falhou (incomoda): sem erro e com mapa, mas 59 de 60 células diferem do mapa diário — ver seção 4 |
| S04 | Faixa do topo (antes, Sidebar) | Datas digitadas: data inicial **igual ou posterior** à final | Mensagem de erro e botão de análise **desabilitado** | ☑ OK (03/12/2026, na barra lateral). Reaplicado em 10/12/2026 na faixa do topo: **falhou** na primeira tentativa (o campo recusava, em inglês, datas a mais de 10 anos do valor atual: com o BTC-USD na série completa, "De" não aceitava nada depois de 17/09/2024); corrigido no mesmo dia com limites largos no campo. Depois da correção: "A data inicial deve ser anterior à data final.", botão desabilitado e análise na tela mantida |
| S05 | Faixa do topo (antes, Sidebar) | Datas digitadas: data final **no futuro** | Mensagem de erro e botão desabilitado | ☑ OK com ressalva: o próprio campo recusa a data, mas a mensagem é do Streamlit, em inglês, e o botão segue habilitado (usa a última data válida); corrigido em 03/12/2026). Reaplicado em 10/12/2026 na faixa do topo (Até 20/12/2026): ☑ OK, "A data final não pode estar no futuro (hoje é 10/12/2026).", botão desabilitado e análise mantida |
| S06 | Faixa do topo (antes, Sidebar) | Datas digitadas válidas (ex.: 01/01/2023 a 31/12/2023) | Botão habilitado; análise roda | ☑ OK (ressalva cosmética: com um só ano, o eixo Y do mapa mostra 2,022.8 … 2,023.4); corrigido em 03/12/2026). Reaplicado em 10/12/2026 na faixa do topo: ☑ OK, botão habilitado e análise refeita sozinha (01/01/2023 a 31/12/2023, mapa de calor com o eixo "2023") |
| S07 | Análise Individual | Período muito curto (ex.: 15 dias) em frequência mensal | Mensagem de dados insuficientes ou aviso; **sem traceback** e sem mapa de calor quebrado | ☑ OK |
| S08 | Análise Individual | `BTC-USD`: verificar o gráfico de sazonalidade e a volatilidade mensal | Sem erro; valores plausíveis; textos "O que significa?" presentes | ☑ OK (ressalva cosmética: eixos "Pct_Change" e "Date" no gráfico de variação percentual); corrigido em 03/12/2026) |
| S09 | Risco e Retorno | `BTC-USD`, 5 anos | Página carrega. A **data do pior drawdown** aparece junto da métrica | ☑ OK (31/12/2022; o marcador do gráfico usa ponto decimal: -63.66%) |
| S10 | Risco e Retorno | `CL=F` com período que inclui **abril de 2020** (ex.: 01/01/2020 a 31/12/2020) | Mensagem **clara** dizendo que há preço zero ou negativo e que retorno percentual e drawdown não podem ser calculados. **Sem traceback** e sem texto cru de exceção | ☑ OK em frequência diária. Em mensal o fechamento de abril/2020 é positivo e a regra não dispara (só o alerta de qualidade) |
| S11 | Risco e Retorno | `CL=F` em período sem preço negativo (ex.: 2023) | Funciona normalmente | ☑ OK |
| S12 | Comparação | `CL=F` + `BTC-USD`, período de 2020 | `CL=F` é **excluído com aviso** (preço ≤ 0); a comparação segue sem erro com os demais; Base 100 e correlação aparecem | ☑ OK com 3 ativos (+ ^GSPC). Com só 2, o aviso de dados insuficientes aparece corretamente |
| S13 | Comparação | Dois ativos com históricos de início diferentes (ex.: `BTC-USD` e um ativo de IPO recente), 10 anos | Aviso de **períodos divergentes**. Com "Comparar apenas o período comum" marcado, os dois são cortados no intervalo comum | ☑ OK (BTC-USD + ARM, IPO em 14/09/2023) |
| S14 | Comparação | Frequência **mensal** e depois **semanal** com 3 ativos de calendários diferentes (ex.: `BTC-USD`, `PETR4.SA`, `^GSPC`) | Tabela de dados **sem datas duplicadas** nem linhas quebradas (alinhamento por fim de período) | ☑ OK: mensal com 60 linhas e semanal com 258, sem datas duplicadas (semanal sempre no domingo) |
| S15 | Comparação | Selecionar 5 ativos | Aceita 5 e não permite o sexto | ☑ OK ("A comparação aceita no máximo 5 ativos.") |
| S16 | Indicadores Técnicos | Ativo em **R$** (ex.: `PETR4.SA`) e depois em **US$** (ex.: `AAPL`) | O rótulo do eixo/legenda de preço mostra a moeda correta (R$ e US$) | ☑ OK (Preço (R$) e Preço (US$)) |
| S17 | Simulação de Aportes | Abrir pelo menu; rodar com `BTC-USD` | A página aparece no menu e roda sem erro. Anote se o texto da simulação histórica e os rótulos "pior/mediana/melhor" estão presentes (serão revisados no Bloco 4) | ☑ OK (rótulos já em Menor/Mediana/Maior retorno histórico) |
| S18 | Downloads CSV | Em cada uma das 4 páginas (Análise Individual, Risco e Retorno, Indicadores Técnicos, Comparação), clicar em baixar CSV | O arquivo baixa. O nome não tem acento, espaço nem `^` (ex.: `^BVSP` vira um nome limpo). Abre no Excel com colunas separadas e acentos corretos. Anote o separador usado | ☑ Falhou (incomoda) no Excel: nomes limpos (ex.: `BVSP_risco_retorno.csv`), mas separador vírgula, ponto decimal e UTF-8 sem BOM. **Corrigido em 03/12/2026:** ponto e vírgula como separador, vírgula decimal e UTF-8 com BOM |
| S19 | Sidebar | Digitar um ticker **inexistente** | Mensagem clara de ticker não encontrado | ☑ OK |
| S20 | Sidebar | Digitar um ticker **válido fora do catálogo** | Funciona e avisa que o ativo não tem metadados do catálogo | ☑ OK ("fora do catálogo do Argos") |

---

## 2. Registro dos problemas

Para cada cenário que falhou, preencher:

| ID do cenário | O que apareceu | Mensagem de erro (copiar) | Prints / arquivo | Gravidade (bloqueia / incomoda / cosmético) |
| --- | --- | --- | --- | --- |
| S03, S28 | Em frequência semanal, o mapa "Variação Mensal Histórica" e as médias sazonais (inclusive na Comparação) diferem dos da frequência diária. BTC-USD 2022: fev 12,24% → -0,55%; mar 5,43% → 24,16%. Causa: a semana que cruza a virada do mês fica no mês do último pregão, então o "fechamento do mês" passa a ser o da última semana inteira. Contradiz o texto "independentemente da frequência escolhida". Os ícones de explicação sazonal usam a mesma série da tela. **Corrigido em 03/12/2026:** a seção sazonal e a aba Tendência passaram a usar os fechamentos diários; reconferido no navegador | — | — | incomoda (corrigido) |
| S18 | CSVs com vírgula como separador, ponto decimal e UTF-8 sem BOM, com acentos nos cabeçalhos ("Observações", "Frequência"). No Excel em português tende a abrir tudo numa coluna e com acentos trocados. `dataframe_to_csv_bytes` já aceita `sep=";"`, `decimal=","` e `bom=True`, mas as páginas não usam. **Corrigido em 03/12/2026:** esse formato virou o padrão (ponto e vírgula como separador, vírgula decimal e UTF-8 com BOM), inclusive para os números da coluna mista "Valor" | — | — | incomoda (corrigido) |
| S05 | Data futura: o campo recusa, mas a mensagem é do Streamlit, em inglês. **Corrigido em 03/12/2026:** os limites saíram do campo de data; a validação do Argos mostra "A data final não pode estar no futuro (hoje é …)" e desabilita o botão | "Date set outside allowed range. Please select a date on or before 03/12/2026." | — | cosmético (corrigido) |
| S06 | Mapa de calor com um só ano: eixo Y numérico com decimais e separador em inglês. **Corrigido em 03/12/2026:** anos como categorias (eixo mostra só "2023") | — | — | cosmético (corrigido) |
| S08 | Gráfico "Variação Percentual — Diário" com títulos de eixo crus ("Pct_Change", "Date"); a tabela "Dados Processados" também mostra "Pct_Change". **Corrigido em 03/12/2026:** eixos "Data" e "Variação (%)"; tabela com Data, Abertura, Máxima, Mínima, Fechamento e Variação (%) | — | — | cosmético (corrigido) |
| S09, S30 | Ponto decimal em textos: marcador "Pior Queda: -63.66%" e "taxa livre de risco de 0.00% ao ano" (aba Risco da Comparação). **Corrigido em 03/12/2026:** marcadores ("Pior Queda: -14,92%", Máx, Mín), cartão do Sharpe e textos da taxa com vírgula; os gráficos das páginas passaram a usar separadores brasileiros nos eixos e no hover | — | — | cosmético (corrigido) |
| S30 | Aba Risco: a coluna Sharpe fica parcialmente cortada e exige rolagem horizontal (a tabela da aba Dados também rola); a barra de ferramentas do Plotly cobre parte da legenda do Base 100 ("Ouro", "Solana"). **Corrigido em 03/12/2026:** a tabela de métricas cabe sem rolagem em 1440×900 (cabeçalhos quebram linha) e a legenda do Base 100 fica abaixo do gráfico. A tabela da aba Dados continua rolando com muitos ativos, por ter uma coluna por ativo. Na conferência no Streamlit Cloud (03/12/2026), a tabela "Ativos comparados" do expansor da metodologia também rolava (largura mínima de 900 px); passou a caber, com o texto quebrando linha | — | — | cosmético (corrigido) |
| S11, S12 | O alerta "Histórico curto na fonte" se baseia no período carregado (CL=F "desde 03/01/2023"; ^GSPC "desde 02/01/2020"), não no histórico da fonte. **Corrigido em 03/12/2026:** tolerância de 10 dias entre o início pedido e o primeiro pregão; BTC-USD em 2023 fica sem alerta | — | — | cosmético (corrigido) |

---

## 3. Depois da execução

1. Cenários **OK** → converter os itens correspondentes de `[~]` para `[x]` em `docs/checklist_pendencias.md`:
   - S01–S03: mapa de calor com `create_monthly_return_matrix` (frequência diária e mensal)
   - S09: data do pior drawdown
   - S10–S12: tratamento de `ValueError` com `CL=F`
   - S14: `PeriodEnd` na página de comparação
   - S16: rótulo da moeda (`price_label`)
   - S17: página "Simulação de Aportes" registrada em `app/main.py`
   - S18: os 4 downloads de CSV
   - S04–S07: validação de datas e filtro vazio
2. Cenários **Falhou** → enviar o registro da seção 2 para correção.
3. Anotar versão do pandas, data e resultado do `pytest` no `docs/checkpoint_qualidade.md`.

---

## Anexo — Bloco 2 (sazonalidade por anos, meses e janela)

Página: **Análise Individual**, seção "Padrões Sazonais", bloco "Explorar anos e meses" (abas "Anos comparados à média" e "Variação entre dois meses"; os resultados aparecem ao mudar as escolhas, sem botão). Use `BTC-USD`, período longo (5 anos ou mais), frequência diária.

| ID | Passos | Resultado esperado |
| --- | --- | --- |
| S21 | Escolher 1 ano, deixar meses e janela vazios, clicar "Aplicar filtro" | Gráfico com duas barras por mês (média de todos os anos × média do recorte), tabela com média, diferença em p.p., mediana, % de anos positivos e N; texto metodológico visível acima do formulário |
| S22 | Escolher entrada = Set e saída = Out, sem anos, "Aplicar filtro" | Janela "fechamento de Set → fechamento de Out"; para cada ano, o retorno da janela é igual à célula de outubro do mapa de calor do mesmo ano |
| S23 | Escolher entrada = Nov e saída = Fev | Anos rotulados pelo ano da entrada; o último ano só aparece se houver fechamento de fevereiro seguinte |
| S24 | Aplicar sem ano e sem janela; depois só a entrada sem a saída; depois entrada igual à saída | Aviso claro em cada caso, sem erro na tela; trocar de ativo não mantém o filtro do ativo anterior |

Conferências adicionais: (a) o mês em andamento não entra nas médias e há uma linha de aviso; (b) com todos os anos selecionados, a "média do recorte" é igual à "média de todos os anos"; (c) nenhum texto novo usa "melhor mês", "pior mês", recomendação ou previsão.

## Anexo — Bloco 3 (Comparação)

Página: **Comparação de Ativos**. Use `BTC-USD`, `AAPL`, `GC=F` (ou 5 ativos de classes diferentes), período de 5 anos, frequência Diária.

| ID | Passos | Resultado esperado |
| --- | --- | --- |
| S25 | Aba "Desempenho": clicar uma vez no nome de um ativo na legenda; depois dois cliques em outro | O primeiro some/volta; o segundo isola; a linha "Dica: clique no nome de um ativo..." aparece abaixo do gráfico |
| S26 | Aba "Sazonalidade" | Gráfico de barras agrupadas (12 meses × ativos), tabela com "média (N=...)" por ativo e mês, textos metodológicos visíveis; ativo de histórico curto mostra N menor |
| S27 | Comparar com "Comparar apenas o período comum" ligado e desligado | N por ativo na aba Sazonalidade muda coerentemente; nenhum erro |
| S28 | Frequência Mensal e Semanal | A aba Sazonalidade continua funcionando (médias iguais às de frequência diária, salvo diferenças de fechamento) |
| S29 | "Destaques do Período" | Rótulos: "Maior retorno acumulado no período analisado", "Menor retorno acumulado no período analisado", "Menor queda máxima observada", "Maior Sharpe no período analisado" |
| S30 | 5 ativos de classes diferentes em tela padrão | Todas as abas legíveis, sem corte horizontal |

## Anexo — Bloco 4 (Simulação Histórica)

| ID | Passos | Resultado esperado |
| --- | --- | --- |
| S31 | Abrir a página "Simulação Histórica de Aportes" | No topo, o aviso com o texto exato: "Esta é uma simulação histórica hipotética. Ela mostra como um valor teria evoluído no período selecionado, sem representar previsão, recomendação ou garantia de resultado futuro." |
| S32 | Carregar `BTC-USD`, 5 anos, mensal; abrir "Histórico carregado" | Premissas: preço de fechamento, sem ajuste por dividendos, sem corretagem, taxas ou impostos, valores na moeda do ativo |
| S33 | Seção "Como terminaram as diferentes janelas" | Colunas: Menor retorno histórico, Início da janela de menor retorno, Mediana, Maior retorno histórico, Início da janela de maior retorno, Janelas com retorno positivo; nenhuma palavra "pior" ou "melhor" |
| S34 | Tentar `^TNX` | Mensagem de que é uma taxa de juros e não pode ser simulada |

## Anexo — Bloco 5 (Como ler este gráfico)

| ID | Passos | Resultado esperado |
| --- | --- | --- |
| S35 | Em cada página (Análise Individual, Comparação, Risco e Retorno, Indicadores Técnicos, Simulação), abrir o botão "ℹ️ Como ler este gráfico" abaixo de cada gráfico | Quatro linhas: O que mede, O que mostra, Principal cuidado, O que não permite concluir; texto coerente com o gráfico visto |
| S36 | Indicadores Técnicos: ligar RSI, MACD, ATR, volume e volatilidade móvel | Cada gráfico tem o seu botão, com o texto do indicador correspondente |
| S37 | Conferir o layout dentro e fora das caixas com borda | O botão não quebra o layout nem repete o texto da caixa "O que significa?" de forma confusa |

## Anexo — Bloco 6 (Tendência histórica)

Página: **Comparação de Ativos**, aba "📐 Tendência". Use `BTC-USD` e `AAPL`, período de 5 anos, frequência Diária.

| ID | Passos | Resultado esperado |
| --- | --- | --- |
| S38 | Abrir a aba; janela de 12 meses | Texto "Tendência histórica..." no topo; título "Retorno móvel de 12 meses — tendência histórica"; os primeiros 12 meses da série ficam sem ponto (vazios, não zero) |
| S39 | Trocar a janela para 3 e para 6 meses | O gráfico e o título mudam; a linha começa mais cedo |
| S40 | Trocar o ativo de referência | A razão de desempenho é recalculada contra o novo ativo; o ativo escolhido some da lista de linhas da razão |
| S41 | Conferir a tabela | "Início comum" é o primeiro mês em que os dois ativos têm dado; a razão do último mês e a diferença em p.p. batem com o fim das linhas |
| S42 | Mudar o período da comparação (ex.: 3 anos) e comparar | A razão muda (depende da data inicial); o aviso sobre isso está visível; botões "Como ler este gráfico" abrem os roteiros de tendência |
| S43 | Ativos com históricos diferentes (um recente, como um criptoativo novo) | Sem erro; o início comum acompanha o ativo mais recente |

---

## 4. Execução de 03/12/2026

Executado no app local (Streamlit 1.63, pandas 3.0.5, viewport 1440×900), com dados reais do Yahoo Finance. O `pytest` da mesma data passou com 1.620 testes e `core/` em 100%. Os cenários S01–S20 estão na tabela da seção 1. Os problemas estão na seção 2.

**Mudança de layout desde o Anexo do Bloco 2.** O bloco "Explorar anos e meses" não tem mais o formulário com "Aplicar filtro". Agora há "Anos comparados à média" e "Variação entre dois meses", que reagem na hora. S21–S24 foram conferidos no equivalente atual.

| ID | Resultado |
| --- | --- |
| S21 | OK no layout atual: a tabela tem média de todos os anos, variação no ano, diferença em p.p. e N ("Anos na média"). Mediana e % de anos com alta ficam na "Variação entre dois meses". O texto metodológico está visível |
| S22 | OK: set → out, para cada um dos 10 anos (2017–2026), é igual à célula de outubro do mapa de calor |
| S23 | OK: nov → fev rotulado pelo ano de partida; 2026 fica de fora porque ainda não existe fev/2027 |
| S24 | OK: "Escolha meses de partida e de chegada diferentes." e "Escolha ao menos um ano para ver a comparação."; sem erro |
| S25 | OK: um clique oculta e dois cliques isolam; a dica aparece abaixo do gráfico |
| S26 | OK: barras agrupadas e tabela (N também no hover); em 10 anos, SOL-USD tem N = 6 e BTC-USD tem N = 9 ou 10 |
| S27 | OK: com o período comum (10/04/2020 a 01/12/2026), todos ficam com N = 6 |
| S28 | Funciona, mas as médias semanais diferem bastante das mensais (BTC fev 9,98% → 4,97%). Mesma causa do S03 |
| S29 | OK: os quatro rótulos exatos |
| S30 | Legível, com ressalvas cosméticas (coluna Sharpe cortada, legenda sob a barra do Plotly, nomes truncados nos cartões) |
| S31 | OK: texto exato no topo |
| S32 | OK: premissas completas no expander "Detalhes do processamento e premissas" |
| S33 | OK: colunas certas; "pior/melhor" só aparece no texto "Como ler" da calculadora "Se você tivesse investido" |
| S34 | OK: "Não é possível simular '^TNX': é uma taxa de juros (yield)…" |
| S35 | OK: as caixas das 5 páginas têm as quatro linhas (Análise Individual 5, Risco e Retorno 3, Indicadores 6, Simulação 3, Comparação 5) |
| S36 | OK: RSI, MACD, ATR, volume e volatilidade móvel, cada um com seu texto |
| S37 | OK: sem quebra de layout |
| S38 | OK: texto e título; a série de 12 meses começa em jan/2023, sem zeros |
| S39 | OK: 3 meses começa em abr/2022 e 6 meses em jul/2022; o título muda |
| S40 | OK: com o S&P 500 como referência, ele sai da lista; BTC −4,89% e PETR4 −20,50% conferem com a Base 100 |
| S41 | OK: a tabela bate com o fim das linhas (razão e diferença em p.p.) |
| S42 | OK: em 10 anos a razão do BTC passa a +1.803,57%; o aviso está visível e os roteiros abrem |
| S43 | OK: "Início comum" do SOL-USD = 04/2020 |

Conferências extras: a mediana da janela do aporte único (46,41%) e o menor retorno (−46,41%) coincidem em valor absoluto só até a segunda casa (−46,4098% e 46,4134%), conferido com os dados do gráfico.
