# Checklist de Pendências — Pós-Reunião 30/09/2026

Lista consolidada das deliberações da reunião com o orientador, organizada por prioridade e fase de execução. Ver `docs/ata_reuniao_2026-09-30.md` para o contexto completo.

**Última atualização:** 10/12/2026 (período e frequência no topo da página; ver a seção final) · **Testes:** 1.681 passando, cobertura de `core/` em 100%. Limpeza anterior dos itens obsoletos: 29/11/2026 (ver o adendo).

## Como usar este checklist

Legenda de status:

- `[x]` **Concluído e validado** (implementado e confirmado por testes ou por conferência na interface).
- `[~]` **Implementado, aguardando validação** (código entregue, mas ainda sem teste automatizado ou sem conferência visual/aplicação).
- `[ ]` **Pendente**.

Regras:

- Só marcar `[x]` quando o item estiver implementado **e** validado (não apenas codificado).
- Itens de "Prioridade alta" bloqueiam o avanço para as fases seguintes do plano de trabalho.
- Mudanças de escopo devem ser registradas como adendo a este arquivo (ver "Adendo de 07/10/2026"), não como edição silenciosa.

Decisões já tomadas (registro):

- Mantidas as 13 classes/grupos do catálogo; digitação livre de ticker incluída, com a seleção hierárquica como fluxo principal.
- RSI no método de Wilder; Bandas de Bollinger com desvio-padrão amostral (`ddof=1`); RSI de série plana resulta em `NaN`.
- Anualização: √252 para dados diários (52 semanal, 12 mensal), aplicada a todas as classes de ativos para manter comparabilidade.
- Tabelas sem separador de milhar (comportamento atual mantido).
- Sistema posicionado como ferramenta de pesquisa e educação financeira; sem recomendação de investimento.
- Pergunta de pesquisa: **opção A** (ferramenta de apoio à interpretação, compreensível para usuários sem formação em finanças), escolhida em 07/10/2026. Previsão e validação temporal de modelos ficam como trabalho futuro.

---

## Prioridade alta

- [x] Definir escopo acadêmico e pergunta de pesquisa — opção A escolhida em 07/10/2026 (ver `docs/validacao_academica.md`)
- [~] Adicionar explicações educativas às métricas de risco (Fase 2)
- [~] Revisar e documentar indicadores técnicos (Fase 3) — descrições, fórmulas e limitações em `core/indicator_docs.py`; falta MACD com controles próprios
- [~] Melhorar mensagens sobre histórico disponível (Fase 5)
- [~] Separar claramente análise histórica de recomendação (Fase 1, transversal) — avisos centralizados e lista de frases proibidas testada; revisar a cada nova página
- [x] Corrigir e documentar a seleção de ativos (Fase 0/5) — `docs/catalogo-de-ativos.md` revisado e testado
- [ ] Validar todos os fluxos atuais após alterações (Fase 8, contínuo) — checkpoint em `docs/checkpoint_qualidade.md`
- [x] Implementar e validar digitação livre de ticker (ver Seção 2) — lógica testada (`core/ticker_input.py`); falta conferência final na barra lateral — conferido no navegador em 03/12/2026 (S19, S20)

## Prioridade média

- [~] Reutilizar cards de destaque na comparação (Fase 6)
- [x] Criar glossário educativo (Fase 1/4) — 10 termos, testado
- [~] Criar simulação histórica de aportes (Fase 7) — entregue em 07/10 (`core/simulation.py`, página e testes); aguarda validação do formato com o orientador
- [~] Melhorar tabelas e tooltips (Fase 4)
- [~] Consolidar componentes visuais (Fase 4)
- [~] Adicionar metadados nos gráficos (Fase 5/6)

## Prioridade baixa

- [~] Revisar nome "Argos DataLab" (Fase 10) — 24/10/2026: adotado provisoriamente "Argos — Plataforma de Análise Histórica de Ativos Financeiros" (sem "DataLab" e sem mitologia); lista de nomes descritivos institucionais a apresentar ao orientador
- [x] Refinar identidade visual (Fase 10) — **feito** (encerrado em 29/11/2026): marca Argo Navis aplicada em 28/11/2026 (`docs/identidade_visual.md`)
- [x] Adicionar mais classes e ativos (Fase 10) — **feito** (encerrado em 29/11/2026): catálogo ampliado para 148 ativos, com catálogo editável na instalação local (etapa 4 da DL2)
- [x] Criar modelos avançados de previsão (fora do escopo atual) — **não se aplica** (encerrado em 29/11/2026): linha preditiva encerrada (DV2, 08/11/2026)
- [x] Integrar dados fundamentais, sentimento ou on-chain (fora do escopo atual) — **não se aplica** (encerrado em 29/11/2026): fora do escopo da pergunta A (`docs/fora_do_escopo.md`)
- [x] Expandir para recomendação personalizada — **não recomendado nesta fase** — **não se aplica** (encerrado em 29/11/2026): recomendação fora do aprovado (DL1)

---

## Detalhamento por seção da ata

### 1. Direcionamento geral
- [x] Registrar no projeto que as funcionalidades atuais são um protótipo evolutivo (selo na interface e texto em "Sobre o Projeto") — feito em 29/11/2026 (selo na barra lateral de todas as páginas e texto no Sobre o Projeto)
- [x] Definir nome/identidade visual somente após nova conversa com o orientador — **feito** (encerrado em 29/11/2026): nome Argos e marca Argo Navis escolhidos (28/11/2026)

### 2. Seleção e catálogo de ativos
- [~] Exibir nome amigável, ticker e descrição em toda seleção de ativo
- [x] Confirmar se as 13 classes são necessárias para a primeira versão → **confirmado: manter as 13**
- [x] Documentar o critério usado para escolher os ativos do catálogo
- [x] Registrar que a seleção atual é amostra inicial, não o universo do mercado (aviso em `core/catalog_notice.py`)
- [x] Avaliar digitação opcional de ticker para usuários avançados → **decidido: incluir nesta fase**
- [x] Implementar campo de digitação livre de ticker (modo alternativo à seleção hierárquica) — conferido no navegador em 03/12/2026 (S19, S20)
- [x] Validar ticker digitado contra o yfinance antes de prosseguir — conferido no navegador em 03/12/2026 (S19, S20)
- [x] Exibir mensagem de erro clara quando o ticker não existir ou não retornar dados — conferido no navegador em 03/12/2026 (S19)
- [~] Manter seleção hierárquica como fluxo principal/padrão para iniciantes

### 3. Período e frequência
- [x] Informar quando o ativo não possui histórico suficiente — conferido no navegador em 03/12/2026 (S07, S20)
- [~] Não sugerir que "10 anos" garante dez anos de dados reais
- [x] Exibir período efetivamente utilizado após a consulta — conferido no navegador em 03/12/2026 (S06)
- [x] Exibir quantidade real de observações — conferido no navegador em 03/12/2026 (S06)
- [x] Diferenciar "período solicitado" de "período disponível" — conferido no navegador em 03/12/2026 (S06)
- [x] Documentar que criptos e ativos recentes podem ter histórico menor — `docs/fontes_e_tratamento_de_dados.md`, seções 5 e 8
- [x] Tratar corretamente ativos com datas de início diferentes — período comum e alinhamento por fim de período (PeriodEnd) aplicados em `core/`; integrado na página de comparação em 07/10; falta conferir no navegador — conferido no navegador em 03/12/2026 (S13, S14, S43)
- [x] Avaliar frequências semestral e anual — implementadas em 24/10/2026 (semestres de janeiro a junho e de julho a dezembro; ano civil; fatores de anualização 2 e 1; aviso de último período em andamento)

### 4. Análise Individual
- [~] Exibir fonte dos dados e data da última atualização
- [x] Mensagem quando houver dados insuficientes — conferido no navegador em 03/12/2026 (S07, S12)
- [~] Indicar que lacunas podem vir de indisponibilidade do ativo
- [x] Revisar fallback de logos (URL indisponível → emoji) — coberto por `test_asset_logos.py`
- [~] Confirmar rótulo "anualizada" na volatilidade
- [~] Explicação curta do mapa de calor de sazonalidade
- [ ] Diferenciar retorno mensal de valorização acumulada — `create_monthly_return_matrix` integrada ao mapa de calor da Análise Individual em 07/10; falta conferir no navegador
- [~] Tooltip com unidade, período e interpretação

### 5. Indicadores técnicos
- [x] Revisar todos os indicadores hoje disponíveis
- [~] Reduzir ao conjunto priorizado (ver ata) — SMA, EMA, Bollinger, RSI, MACD, ATR, volatilidade móvel e volume
- [x] Descrição simples por indicador
- [x] Fórmula/lógica de cálculo por indicador
- [x] O que o indicador mede
- [x] Limitações do indicador
- [~] Não apresentar indicador como sinal automático de compra/venda
- [x] Separar visualização de geração de sinal
- [x] Avaliar uso futuro como variável preditiva (depende de hipóteses e variáveis-alvo) — **não se aplica** (encerrado em 29/11/2026): linha preditiva encerrada (DV2)
- [x] Criar tabela de features para modelos futuros (`core/features.py`)
- [~] Documentar parâmetros (janelas, períodos)
- [x] Auditar vazamento de informação futura (look-ahead bias) — testes de truncamento
- [x] Testes unitários por indicador

### 6. Indicadores e modelos futuros
- [x] Criar camada separada para features
- [x] Não misturar visualização, sinal e variável preditiva
- [x] Definir indicadores de entrada dos modelos — **não se aplica** (encerrado em 29/11/2026): tratado no piloto preditivo, encerrado (DV2)
- [x] Definir horizonte de previsão — **não se aplica** (encerrado em 29/11/2026): tratado no piloto preditivo (R6), encerrado (DV2)
- [x] Definir alvo (retorno, direção, volatilidade) — **não se aplica** (encerrado em 29/11/2026): tratado no piloto preditivo (R6), encerrado (DV2)
- [x] Priorizar modelos simples e benchmarks antes de complexos — **não se aplica** (encerrado em 29/11/2026): tratado no piloto preditivo (referência pela média histórica), encerrado (DV2)
- [x] Validação temporal (treino/validação/teste) — **não se aplica** (encerrado em 29/11/2026): tratada no protocolo do piloto preditivo, encerrado (DV2)
- [x] Não confundir acurácia com rentabilidade (registrar no relatório metodológico) — **não se aplica** (encerrado em 29/11/2026): registrado no capítulo da linha preditiva (`docs/pibiti/capitulo_linha_preditiva.md`)

### 7-8. Risco/Retorno e Educação Financeira
- [x] Exibir data do pior drawdown — `get_max_drawdown_date` integrada à página de risco e retorno em 07/10; falta conferir no navegador — conferido no navegador em 03/12/2026 (S09)
- [~] Texto explicativo por métrica (textos prontos na ata)
- [~] Indicar se maior/menor é desejável, com ressalva de contexto
- [~] Exibir unidades (%, R$/US$, índice)
- [~] Explicar taxa livre de risco e fator de anualização
- [~] Indicar limitações de cada métrica
- [x] Criar glossário (retorno, volatilidade, drawdown, Sharpe, correlação, médias móveis, RSI, MACD, Base 100, sazonalidade)
- [~] Separar informação histórica / interpretação estatística / simulação / recomendação
- [~] Eliminar linguagem tipo "compre aqui"/"venda aqui"
- [~] Aviso de que a ferramenta não avalia perfil individual

### 9. Simulação de aportes
- [~] Simulação de aporte hipotético (não personalizado ao perfil real)
- [~] Cenários positivo, negativo, neutro — implementados como pior, mediana e melhor janela histórica
- [~] Comparar aporte único vs. periódico
- [x] Disclaimer de simulação histórica (texto pronto na ata) — conferido no navegador em 03/12/2026 (S31)
- [~] Nunca declarar ativo "barato" ou "caro"

### 10. Comparação de ativos
- [~] Avaliar cards de destaque reaproveitados da Análise Individual
- [~] Exibir metadados dos ativos comparados
- [x] Avisar sobre períodos históricos divergentes entre ativos — conferido no navegador em 03/12/2026 (S13)
- [~] Evitar comparação direta com frequências incompatíveis sem explicação

### 11. Interface
- [ ] Padronizar títulos e subtítulos
- [~] Reduzir poluição visual — em 10/12/2026 saíram o "Período solicitado" do quadro dos dados e a repetição do período sob as datas
- [~] Evitar DataFrames brutos sem interpretação
- [~] Padronizar cores (retorno positivo/negativo) e casas decimais — separadores brasileiros nos gráficos entregues em 07/10; cores ainda duplicadas entre `core/visualizations.py` e `app/ui/colors.py`
- [x] Melhorar responsividade da sidebar — em 10/12/2026 o período e a frequência saíram da barra lateral para a faixa no topo, e a barra ficou mais curta; a faixa foi conferida e ajustada em tela de celular (375 px) no mesmo dia

### 12. Componentização
- [x] Card de métrica reutilizável
- [x] Componente de explicação educativa reutilizável
- [~] Seleção de ativos unificada entre páginas
- [~] Seletor de período/frequência unificado
- [x] Componente de tabela padrão
- [x] Componente de aviso metodológico
- [~] Cálculos em `core/`, renderização em `app/` — `core/visualizations.py` ainda contém código de apresentação

### 13. Documentação técnica
- [x] Arquitetura do sistema — `docs/arquitetura.md`
- [x] Catálogo de ativos — `docs/catalogo-de-ativos.md`
- [x] Fontes de dados — `docs/fontes_e_tratamento_de_dados.md`, seção 1
- [x] Tratamento de dados — `docs/fontes_e_tratamento_de_dados.md`, seções 2, 3 e 6
- [x] Cálculo de indicadores — `docs/metodologia_de_calculo.md`, seção 3
- [x] Cálculo de risco — `docs/metodologia_de_calculo.md`, seção 4
- [x] Limitações do yfinance — `docs/fontes_e_tratamento_de_dados.md`, seção 8
- [x] Ativos sem histórico completo — `docs/fontes_e_tratamento_de_dados.md`, seção 5
- [x] Tratamento de dados ausentes — `docs/fontes_e_tratamento_de_dados.md`, seção 7
- [x] Decisões sobre frequência — `docs/fontes_e_tratamento_de_dados.md`, seção 4
- [~] Hipóteses para previsão futura — rascunho em `docs/metodologia_de_calculo.md`, seção 7; com a pergunta A, previsão passou a trabalho futuro (`docs/validacao_academica.md`, seção 8)
- [x] Reforço de que histórico não é previsão — `docs/fontes_e_tratamento_de_dados.md`, seção 9, e `docs/metodologia_de_calculo.md`, seção 8
- [x] Revisar os 3 documentos com o orientador e conferir os pontos marcados como convenção (RSI de Wilder, Bollinger `ddof=1`, √252, taxa livre de risco) — convenções confirmadas em 29/11/2026 e registradas na metodologia (taxa livre de risco de 0%)

### 14. Validação acadêmica
- [~] Revisão teórica sobre análise técnica — estrutura e plano de busca em `docs/validacao_academica.md`, seção 3; capítulo a escrever
- [~] Relacionar indicadores a métodos de análise de dados — tabela em `docs/validacao_academica.md`, seção 3.2 (rascunho)
- [x] Formalizar pergunta de pesquisa — opção A (ferramenta compreensível para leigos), com objetivos O1–O6 em `docs/validacao_academica.md`, seção 1; confirmar o texto com o orientador
- [~] Definir hipóteses, variáveis-alvo, benchmarks — hipóteses H1–H4 em `docs/validacao_academica.md`, seção 2; variáveis-alvo e benchmarks de previsão ficam como trabalho futuro (seção 8)
- [~] Protocolo de validação — técnica, de conteúdo, com usuários e de neutralidade em `docs/validacao_academica.md`, seção 5; validação temporal de modelos mantida como trabalho futuro (seção 8)
- [~] Registrar limitações e resultados negativos — estrutura em `docs/validacao_academica.md`, seção 6; resultados a registrar após a avaliação
- [~] Relatório metodológico para o orientador — esqueleto em `docs/validacao_academica.md`, seção 7
- [x] Testes de valores de referência independentes (cálculo manual, planilha ou outra biblioteca) para SMA, EMA, RSI, retorno, drawdown e Sharpe — feito em 29/11/2026 (`tests/test_valores_referencia.py`, cálculo manual e referências em Python puro; inclui MACD, Bollinger e volatilidade)
- [x] Questionário de interpretação e roteiro da avaliação com usuários (objetivo O6) — **feito** (encerrado em 29/11/2026): instrumentos e roteiro em `docs/pibiti/cep/`, aprovados pelo orientador na CEP-1 (28/11/2026)
- [x] Confirmar com o orientador a necessidade de CEP/TCLE para a avaliação com usuários — **feito** (encerrado em 29/11/2026): confirmado em 09/10/2026 (N14b) e na CEP-1: pedir o parecer

### 15. Qualidade e testes
- [x] Testes para novos indicadores
- [x] Testes para catálogo de ativos
- [x] Testes para logos e fallbacks
- [x] Testes para dados insuficientes
- [x] Testes para ativos sem histórico completo
- [x] Testes para filtros sem resultado — confirmado: `test_get_assets_with_no_match_returns_empty_list` em `test_assets.py`
- [x] Testes para exportação CSV — geração extraída para `core/exports.py` (`dataframe_to_csv_bytes`, `csv_filename`), usada nas 4 páginas; `test_exports.py` (10 testes)
- [x] Validação de datas do período personalizado: `core/date_validation.py` + `test_date_validation.py` (8 testes); a barra lateral exibe o erro e desabilita o botão
- [x] Manter cobertura ≥ 80% (meta), preservar ~95% (atual: 100%)
- [x] Testes de bordas de `comparison.py` e `data_processor.py` — ambos em 100% de cobertura

---

## Adendo de 07/10/2026 — itens incluídos após a ata

### A. Pendências técnicas

Fase 6 (comparação):
- [x] Alinhamento por fim de período (`PeriodEnd`) em `data_processor.py` e `comparison.py` — aplicado e coberto por testes (393 passando em 07/10; 405 em 09/10)
- [x] Usar `PeriodEnd` na página de comparação quando a frequência for semanal ou mensal — já aplicado na página; falta conferir no navegador — conferido no navegador em 03/12/2026 (S14)
- [x] Proteção do Base 100 na página: ativos com preços ≤ 0 são excluídos com aviso (`calculate_drawdown` levanta `ValueError`); falta conferir no navegador com `CL=F` — conferido no navegador em 03/12/2026 (S12)
- [x] Commit da Fase 6 após aplicar e testar — **feito** (encerrado em 29/11/2026): alinhamento por `PeriodEnd` versionado e coberto por testes

Fase 7 e navegação:
- [x] Registrar a página "Simulação de Aportes" em `app/main.py` (arquivo entregue; conferir no navegador) — conferido no navegador em 03/12/2026 (S17)
- [x] Rodar `python -m pytest` com os testes novos (`test_simulation.py`, `test_review_adjustments.py`, `test_visualizations_br.py`, `test_data_processor_edges.py`, `test_comparison_edges.py`) — 393 passando em 07/10/2026; 405 em 09/10/2026

Correções da revisão de 07/10 (`risk_metrics.py`, `analyzer.py`, `visualizations.py`, `state.py`):
- [x] Versões corrigidas aplicadas e testadas (393 passando em 07/10; 405 em 09/10); as integrações nas páginas estão listadas abaixo
- [x] Integrar `get_max_drawdown_date` à página de risco e retorno — feito; conferir no navegador — conferido no navegador em 03/12/2026 (S09)
- [x] Trocar `create_year_month_matrix` por `create_monthly_return_matrix` no mapa de calor — feito; conferir em frequência diária e mensal — conferido no navegador em 03/12/2026 (S01, S02; o semanal ficou como item aberto)
- [x] Passar a moeda do ativo (`price_label`) aos gráficos de preço — feito em Indicadores Técnicos; conferir no navegador — conferido no navegador em 03/12/2026 (S16)
- [x] Capturar `ValueError` de valores ≤ 0 nas páginas de risco e de comparação (ex.: petróleo WTI negativo em abril de 2020) com mensagem clara — feito; conferir com `CL=F` — conferido no navegador em 03/12/2026 (S10–S12)
- [ ] Conferir no navegador as 5 páginas alteradas em 07/10 (Análise Individual, Risco e Retorno, Indicadores Técnicos, Comparação, Simulação de Aportes) e os 4 downloads de CSV
- [x] Decidir se volatilidade e retorno médio sem dados passam a retornar `NaN` em vez de `0.0` — decidido e feito em 29/11/2026: `NaN` sem dados; série constante continua 0,0
- [x] Confirmar com `Select-String` se `sync_asset_widget_state` e `persist_asset_widget_state` são usadas; remover se não forem — nenhum uso encontrado; removidas de `app/ui/state.py`
- [ ] Decidir sobre o símbolo padrão (`BTC-USD` no estado × placeholder vazio na seleção)
- [ ] Tema: fundos claros fixos em `core/visualizations.py` num app de tema escuro; `COLORS` duplicado em `app/ui/colors.py`

Interface e conteúdo:
- [ ] MACD com controles próprios (hoje reutiliza os períodos das EMAs) — **depois do congelamento** (decisão de 29/11/2026); limitação documentada no README, na nota do indicador e na legenda do gráfico
- [x] Contagens automáticas (ativos, grupos, classes) em "Sobre o Projeto" — feito: a página usa `catalog_stats` e `group_counts`, calculados do catálogo
- [x] Padronizar a terminologia "grupos" × "classes" — feito em 24/10/2026: a interface usa "Grupo de ativos" para os 13 itens do menu (campo `group`) e "classe" para os 9 tipos (campo `class`)
- [x] Selo "protótipo evolutivo" — feito em 29/11/2026

Qualidade (continuação da Fase 8):
- [x] Cobrir as 9 linhas restantes (`test_coverage_gaps.py`, 12 testes; `core/` em 100%): `assets.py` (331, 343, 351), `data_loader.py` (96, 119, 157), `indicator_docs.py` (114), `indicators_extra.py` (43), `data_availability.py` (107)
- [ ] Atualizar `docs/checkpoint_qualidade.md` a cada fase

### B. Pendências acadêmicas

- [~] 1. Revisão teórica sobre análise técnica (capítulo de 8 a 15 páginas com referências) — estrutura e plano de busca prontos; capítulo a escrever
- [x] 2. Pergunta de pesquisa — **opção A escolhida em 07/10/2026**; B e C não foram adotadas; C (previsão) fica como trabalho futuro
- [~] 3. Matriz de literatura (20 a 30 trabalhos) — colunas e pontos de partida em `docs/validacao_academica.md`, seções 3.4 e 3.5; busca a fazer
- [~] 4. Hipóteses — reformuladas para a pergunta A (H1–H4); variáveis-alvo e horizontes de previsão passam a trabalho futuro
- [x] 5. Benchmarks e modelos simples (regressão, classificação, ARIMA, Random Forest) — trabalho futuro, fora do escopo da pergunta A — **não se aplica** (encerrado em 29/11/2026): trabalho futuro; o piloto preditivo foi encerrado (DV2)
- [~] 6. Protocolo de validação — reformulado em quatro frentes (técnica, conteúdo, usuários, neutralidade); validação temporal de modelos é trabalho futuro
- [~] 7. Relatório metodológico para o orientador — esqueleto pronto; depende das demais pendências

Ordem de dependência: 2 define 4; 1 e 3 alimentam 4; 7 reúne tudo. Com a pergunta A, o item 5 deixa de ser dependência do 6.

### C. Dúvidas para o orientador (registrar a resposta ao lado)

- [~] Nome "Argos DataLab" e identidade visual: manter ou revisar? — nome provisório "Argos" em uso; decisão definitiva na próxima reunião com o orientador
- [x] As 13 classes/grupos bastam para a primeira versão? — **feito** (encerrado em 29/11/2026): respondido: manter as 13 (seção 2 deste checklist)
- [ ] O critério de seleção do catálogo está adequado como amostra inicial?
- [ ] Incluir frequências semestral e anual? São estatisticamente adequadas?
- [x] Confirmar a convenção de anualização (√252 diário) e a taxa livre de risco do Sharpe — confirmadas em 29/11/2026: √252 e taxa de 0%
- [x] Aprovar RSI de Wilder, Bollinger com `ddof=1` e RSI plano = `NaN` — os três confirmados em 29/11/2026 e registrados na metodologia
- [x] Quais indicadores serão features futuras de modelos? (trabalho futuro com a pergunta A) — **não se aplica** (encerrado em 29/11/2026): linha preditiva encerrada (DV2)
- [x] Horizonte e alvo da previsão: retorno, direção ou volatilidade? (trabalho futuro com a pergunta A) — **não se aplica** (encerrado em 29/11/2026): linha preditiva encerrada (DV2)
- [x] Confirmar que previsão e validação temporal de modelos ficam como trabalho futuro, fora do escopo da pergunta A — **feito** (encerrado em 29/11/2026): a reformulação preditiva foi tentada e encerrada (D1, DV2); previsão volta a trabalho futuro
- [x] Avaliação da compreensão com usuários sem formação em finanças: aprovar o formato (questionário, SUS, versão com × sem camada educativa) ou a alternativa por especialistas — **feito** (encerrado em 29/11/2026): delineamento e instrumentos aprovados na CEP-1 (28/11/2026)
- [x] A avaliação com usuários exige parecer do CEP e TCLE? — **Sim** (09/10/2026): o CEP exige parecer favorável antes da coleta; o TCLE não o substitui; só adultos (18+)
- [ ] Simulação de aportes: formato aprovado? (aporte único × periódico, valor hipotético, janelas históricas, sem recomendação)
- [ ] Estrutura esperada do relatório metodológico
- [ ] Prazo da próxima entrega ou apresentação

---

## Adendo de 09/10/2026 — Plano de Ajustes 2

Origem: reunião de 07/10/2026 e respostas de 09/10/2026 (duas rodadas). Detalhes em `docs/ata_reuniao_2026-10-07.md`, `docs/plano_de_ajustes_2.md` e `docs/llm_7b_especificacao.md`. Os itens abaixo seguem a legenda do início deste arquivo.

Decisões registradas:

- Home, "Get Started" e vídeo de abertura ficam para depois das funcionalidades, junto com a Fase 10 (Plano 3).
- Sazonalidade: janela de retorno do fechamento do mês de entrada ao fechamento do mês de saída, composta; setembro→outubro é o retorno de outubro. Recorte por anos **só na Análise Individual**; exibir também mediana e proporção de anos positivos.
- Simulação: manter apenas as janelas móveis históricas existentes; a janela sazonal por ano atende ao exemplo do orientador.
- Comparação: sem tabela com mais de 5 ativos; sem recorte por anos.
- Tendência: retorno móvel e razão de desempenho; sem regressão.
- Linguagem descritiva em toda a interface.
- LLM: componente de apoio à interpretação e à educação financeira no relatório da pergunta A, não núcleo metodológico. OpenAI, `gpt-5-mini` (principal) e `gpt-5-nano` (comparação). A 7B só começa depois que a 7A atingir todos os limiares; aprovação do orientador informada como condicional.
- Avaliação O6 só com adultos (18+), com TCLE.
- Relatórios do PIBITI registram a mudança de escopo (cronograma original, executado, alterações e justificativas, conexão com o objetivo geral).
- Datas: Relatório Parcial até 31/03/2027; Relatório Final e Resumo Expandido até 28/08/2027; defesa do TCC até 31/10/2027. SBBD: chamada de demos até abril/2027, evento em setembro/2027.
- Demonstração: ao vivo com dados salvos em cache; reserva obrigatória em screencast de até 5 min; reserva secundária em versão online pública.
- Trabalho colaborativo e autoria: nada confirmado; **não registrar em contribuições**; tratar no próximo plano.
- Não há defeitos de seleção de ativos ou logos.
- CEP: parecer favorável obrigatório antes da coleta da O6 (adultos, com TCLE).
- Limites de uso da LLM em três camadas (sessão, navegador, global persistente). Avaliação humana da 7A por três avaliadores independentes, com calibração e kappa ponderado ≥ 0,60.
- Evidência escrita das decisões do orientador: `docs/pibiti/decisoes_orientador.md`.
- Versão pública no Streamlit Community Cloud **sem** explicação assistida; explicação ativa só na demonstração ao vivo e no screencast (decidido por delegação).
- Revisão por pessoa da área de educação: depois do congelamento da versão.

### D. Plano 2 — tarefas por bloco

Bloco 1 — Consolidação e contribuições:
- [x] Executar o roteiro de navegador das 5 páginas e dos 4 downloads de CSV e converter os `[~]` em `[x]` — roteiro pronto em `docs/roteiro_conferencia_navegador.md`; falta executar — conferido no navegador em 03/12/2026 (S01–S43; resultados em `docs/roteiro_conferencia_navegador.md`, seção 4)
- [x] Verificar a versão do pandas e tratar o preenchimento de lacunas em `pct_change` — ajuste aplicado com `core/returns_utils.py` (`simple_returns`) em `comparison.py`, `analyzer.py`, `indicators_extra.py` e `analise_individual.py`; 8 testes novos; falta rodar o `pytest` (405 esperados) e o diagnóstico de versão — conferido no navegador em 03/12/2026 (pandas 3.0.5, `[nan, nan, nan]`; pytest com 1.620 testes)
- [~] Criar `docs/contribuicoes.md` sem trabalho colaborativo não confirmado — criado; o autor revisa papéis e a declaração de uso de IA
- [x] Frequência semanal no mapa "Variação Mensal Histórica" e nas médias sazonais (Análise Individual e aba Sazonalidade da Comparação): os valores diferem dos da frequência diária porque a semana que cruza a virada do mês fica no mês do último pregão (roteiro, S03 e S28, 03/12/2026). Decidido pelo autor em 03/12/2026: calcular sempre pelos fechamentos diários. **Feito** em 03/12/2026: `seasonal_source` em `core/seasonality.py`, usado na Análise Individual (mapa, médias, "Explorar anos e meses", explicação assistida sazonal) e nas abas Sazonalidade e Tendência da Comparação; testes em `tests/test_seasonal_source.py`; conferido no navegador (BTC-USD em semanal: 0 de 60 células diferentes do diário; Comparação semanal igual à mensal)
- [x] CSV para o Excel em português: usar `sep=";"`, `decimal=","` e BOM, já previstos em `dataframe_to_csv_bytes`, ou oferecer as duas versões (roteiro, S18). **Feito** em 03/12/2026: esse passou a ser o padrão de `dataframe_to_csv_bytes` (ponto e vírgula como separador, vírgula decimal e UTF-8 com BOM), usado pelos 6 botões de download das 4 páginas; números em colunas mistas (como "Valor" das métricas) também saem com vírgula; o CSV internacional continua disponível por parâmetro; testes em `tests/test_exports.py`
- [x] Ajustes cosméticos do roteiro de 03/12/2026: mensagem em inglês da data futura (S05); eixo Y do mapa com um só ano (S06); eixos "Pct_Change"/"Date" e cabeçalho da tabela "Dados Processados" (S08); ponto decimal em "Pior Queda" e "0.00% ao ano" (S09, S30); coluna Sharpe cortada e legenda sob a barra do Plotly (S30); "Histórico curto na fonte" baseado no período carregado (S11, S12). **Feito** em 03/12/2026: validação das datas pelo Argos, sem os limites do campo (`validate_date_range` com `earliest`); anos como categorias no mapa; rótulos em português no gráfico de variação e na tabela "Dados Processados"; separadores brasileiros em `apply_custom_layout` e vírgula decimal nos marcadores e textos do Risco e Retorno e da Comparação; tabela de métricas sem largura mínima e legenda do Base 100 abaixo do gráfico; tolerância de 10 dias (`START_TOLERANCE_DAYS`) no alerta de histórico curto. Testes em `tests/test_ajustes_cosmeticos_roteiro.py`, `tests/test_date_validation.py` e `tests/test_data_quality.py`; conferido no navegador

Bloco 2 — Sazonalidade por anos, meses e janela (só Análise Individual):
- [x] `core/seasonality.py`: filtro da matriz, resumo (média geral, média do recorte, diferença em p.p., mediana, proporção de anos positivos, N), retorno de janela composta — **feito** (encerrado em 29/11/2026): Bloco 2 entregue (commit `de32483`)
- [x] Testes: regressão com todos os anos, subconjunto, N, janela de 1 mês = retorno mensal, janela de 3 meses = produto, virada de ano, fechamento ausente, mês em andamento, mediana e proporção de positivos — **feito** (encerrado em 29/11/2026): Bloco 2 entregue com testes (`tests/test_seasonality.py`)
- [x] Bloco "Recorte por anos e meses" com "Aplicar filtro" e texto metodológico — **feito** (encerrado em 29/11/2026): Bloco 2 entregue (commit `de32483`)

Bloco 3 — Comparação (apenas lacunas):
- [x] Sazonalidade geral comparada entre ativos, com N por ativo — **feito** (encerrado em 29/11/2026): Bloco 3 entregue (commit `46eacf9`)
- [x] Verificar legenda interativa e aviso de uso — **feito** (encerrado em 29/11/2026): Bloco 3 entregue (item 3.2)
- [x] Verificar a hierarquia Classe → Subclasse → Mercado → Ativos na seleção — **feito** (encerrado em 29/11/2026): verificado e registrado no item 3.3; filtros de subclasse e mercado na Comparação desde 24/10/2026
- [x] Textos descritivos (sem "melhor/pior") — **feito** (encerrado em 29/11/2026): Bloco 3 entregue (item 3.4)

Bloco 4 — Simulação (revisão):
- [x] Texto obrigatório presente; "teria ocorrido"; sem "previsão" ou "quanto investir" — **feito** (encerrado em 29/11/2026): Bloco 4 entregue (commit `3bedb95`)
- [x] Renomear "pior/melhor janela" para rótulos descritivos — **feito** (encerrado em 29/11/2026): Bloco 4 entregue (item 4.3)
- [x] Avisos de preço sem dividendos, custos não incluídos e moeda — **feito** (encerrado em 29/11/2026): Bloco 4 entregue (item 4.4)
- [x] Teste de linguagem neutra na página — **feito** (encerrado em 29/11/2026): Bloco 4 entregue (item 4.6)

Bloco 5 — Educação:
- [x] Inventário de gráficos sem texto e textos no roteiro (mede, mostra, cuidado, não permite concluir) — **feito** (encerrado em 29/11/2026): Bloco 5 entregue (commit `7ee1526`, `docs/inventario_graficos.md`)
- [x] Botão "Como ler este gráfico" com texto fixo — **feito** (encerrado em 29/11/2026): Bloco 5 entregue (`app/ui/chart_guide.py`)
- [x] Teste de linguagem neutra cobrindo todos os textos de `app/ui/` — **feito** (encerrado em 29/11/2026): Bloco 5 entregue (item 5.7)
- [x] Revisão por pessoa da área de educação — **consolidado** (encerrado em 29/11/2026): acompanhado no item 5.6 do Bloco 5 (depois do congelamento)

Bloco 6 — Tendência:
- [x] `core/trend.py`: retorno móvel (3, 6 e 12 meses), razão de desempenho e diferença de retorno móvel — **feito** (encerrado em 29/11/2026): Bloco 6 entregue (commit `5e620b8`)
- [x] Janela visível, rótulo "tendência histórica" e aviso sobre a data inicial — **feito** (encerrado em 29/11/2026): Bloco 6 entregue

Bloco 7 — LLM:
- [x] 7A: avaliação humana por 3 avaliadores (leigo, técnico, neutralidade), calibração e kappa ponderado ≥ 0,60; aprovação registrada em `docs/pibiti/decisoes_orientador.md` — **substituído** (encerrado em 29/11/2026): camada v1.0-experimental (DL1) e avaliação cega da fase 1 (DL1-E, 29/11/2026)
- [x] 7A: `docs/protocolo_prompts_llm.md` (v0.1); `core/llm_context.py`, `llm_prompts.py`, `llm_validation.py`, `llm_eval.py` (puros, testados); 18 casos, 2 modelos, 3 repetições; script de experimento fora do app (`experiments/llm_7a/`); rubrica (`docs/llm_7a_plano_execucao.md`); casos negativos — **código pronto em 10/10/2026; falta rodar o experimento**
- [x] 7A: confirmar na primeira chamada os parâmetros (temperatura, tokens de raciocínio) e verificar preços na página oficial — **substituído** (encerrado em 29/11/2026): camada v1.0-experimental; parâmetros conferidos no aquecimento do Grok e do Gemini
- [x] 7A: relatório de validação (modelo em `docs/relatorio_validacao_7a.md`) e aprovação do orientador registrada por escrito em `docs/pibiti/decisoes_orientador.md` — **substituído** (encerrado em 29/11/2026): relatório da fase 1 (`relatorio_fase1.md`, DL1-E)
- [x] 7A: definir os três avaliadores (N26), marcar a sessão de calibração e enviar o prompt v0.1 ao orientador para revisão — **substituído** (encerrado em 29/11/2026): avaliadores da fase 1 designados em 13/11/2026 (DL2-I)
- [x] 7A: criar chave de API exclusiva (limite US$ 10), rodar `--probe` e depois o experimento completo — **substituído** (encerrado em 29/11/2026): provedores xAI e Gemini da camada v1.0 (DL2-C, DL2-I)
- [x] 7B (só com todos os limiares atingidos): prompts versionados, cliente com timeout e retentativas, auditoria, limites de uso, botão "✨ Explicar esta análise", fallback, segredos fora do Git, documentação — **substituído** (encerrado em 29/11/2026): portão de ativação da DL1; a condição 5 não foi cumprida e a camada com modelo segue em abstenção

Bloco 8 — Fechamento:
- [ ] Atualizar metodologia, arquitetura, checkpoint de qualidade, validação acadêmica (LLM como apoio; O6 só adultos) e este checklist
- [x] Rodar a suíte com cobertura e registrar — **feito** (encerrado em 29/11/2026): rodada a cada entrega; 1.516 testes e `core/` em 100% em 29/11/2026
- [ ] Quadro de escopo para o Relatório Parcial (até 31/03/2027)
- [ ] Registrar a versão (tag), preparar dados em cache, screencast de até 5 min e versão pública

Bloco 9 — Protocolo ético e avaliação com usuários (O6):
- [x] 9.1 Confirmar com o orientador e com o CEP da UFPI procedimento, documentos, prazo e pesquisador responsável (perguntas prontas em `docs/pibiti/cep/checklist_submissao_cep.md`; meta: até 17/10/2026) — feito: orientador na CEP-1 (28/11/2026) e secretaria na CEP-2 (29/11/2026), com os documentos confirmados como completos
- [x] 9.2 Minuta do protocolo de pesquisa (`docs/pibiti/cep/protocolo_pesquisa.md`), 10/10/2026; falta revisão do orientador
- [x] 9.3 Minutas do TCLE (participantes e avaliadores), dos instrumentos e do roteiro de aplicação (`docs/pibiti/cep/`), 10/10/2026; SUS a trocar pela versão validada em português
- [x] 9.5 Avaliadores da 7A incluídos no mesmo protocolo (N25)
- [ ] 9.4 Submeter ao CEP (meta: até 15/12/2026); **nenhuma coleta antes do parecer favorável**
- [x] 9.7 Interruptor `ARGOS_EDU_LAYER` (condição sem camada educativa) e teste implementados em 10/10/2026; conferência no navegador concluída em 29/11/2026, depois de corrigir o glossário da Variação por prazo (CEP-3)
- [ ] 9.8 Pré-teste dos instrumentos, só após o parecer
- [ ] Aplicar sobre a versão congelada e registrar versão e data

### E. Respostas e dúvidas

Respondidas em 09/10/2026:
- [x] N01 home e vídeo depois das funcionalidades · [x] N02 recorte só na Análise Individual · [x] N03 janela fechamento→fechamento · [x] N04 só janelas móveis · [x] N04b janela sazonal atende · [x] N05 mediana e proporção positiva · [x] N06 sem tabela > 5 · [x] N07 retorno móvel e razão · [x] N08 linguagem descritiva · [x] N09 LLM como apoio · [x] N10 SBBD · [x] N12 sem defeitos · [x] N13 relatórios registram escopo · [x] N14 só adultos com TCLE · [x] N15 datas · [x] N17 configuração da LLM · [x] N18 estratégia de demonstração

Respondidas na terceira rodada (09/10/2026):
- [x] N14b CEP exige parecer antes da coleta · [x] N16 trabalho colaborativo adiado · [x] N19 limites em três camadas · [x] N20 três avaliadores, calibração, kappa ≥ 0,60 · [x] N21 evidência em `docs/pibiti/decisoes_orientador.md` · [x] N22 versão pública sem explicação assistida (por delegação) · [x] N23 revisão da educação depois do congelamento · [x] N24 Streamlit Community Cloud (por delegação)

Em aberto:
- [ ] N16: trabalho colaborativo e autoria (Plano 3)
- [x] N25: os avaliadores humanos da 7A exigem tratamento ético próprio? — **feito** (encerrado em 29/11/2026): respondido: no mesmo protocolo (item 9.5 e CEP-1)
- [x] N26: quem são os três avaliadores; o técnico pode ser o desenvolvedor? — **feito** (encerrado em 29/11/2026): respondido: avaliadores designados em 13/11/2026; o desenvolvedor não avaliou
- [x] N27: procedimento, prazo e pesquisador responsável no CEP da UFPI — **feito** (encerrado em 29/11/2026): respondido na CEP-1: o orientador é o responsável; pedir o parecer; submissão até 15/12/2026
- [x] N28: como calcular o kappa ponderado com dimensões diferentes por avaliador (proposta: subconjunto de calibração avaliado por todos) — **feito** (encerrado em 29/11/2026): na fase 1, os dois avaliadores pontuaram todas as aplicações em todos os itens (DL1-E)
- [x] N29: regra por resposta (100% factual) × limiar agregado (≥ 95%): vale o mais rígido? — **substituído** (encerrado em 29/11/2026): critérios de aceitação da DL1-E (zero violação das 17 verificações e 70% dos casos)
- [ ] N30: confirmar que "depois" (N23) é depois do congelamento

---

## Andamento do Plano 2 — atualização de 09/10/2026

### Bloco 1 — Consolidação (código concluído)
- [x] Retorno por variação percentual sem preenchimento de lacunas (`core/returns_utils.py`, `simple_returns`; usado em `analyzer.py`, `indicators_extra.py`, `analise_individual.py`; `comparison.py` já usava fórmula equivalente) — 8 testes em `tests/test_returns_gap.py`
- [x] Alinhamento por `PeriodEnd` coberto por `tests/test_comparison_align.py` (4 testes)
- [x] `pytest`: 405 passando, 1081 instruções, `core/` em 100% (pandas 3.0.5)
- [x] Roteiro de conferência no navegador (`docs/roteiro_conferencia_navegador.md`, S01–S20) — executar e registrar — conferido no navegador em 03/12/2026 (S01–S43)
- [~] `docs/contribuicoes.md` — conferir o texto da seção de uso de IA ("a confirmar pelo autor")
- [x] Commit do Bloco 1 — **feito** (encerrado em 29/11/2026): commit `41800b2`

### Bloco 2 — Sazonalidade por anos, meses e janela (código entregue)
- [~] `core/seasonality.py` (`filter_monthly_matrix`, `seasonal_summary`, `window_returns`, `window_summary`, `monthly_closes`, `exclude_month_in_progress`) — 20 testes em `tests/test_seasonality.py`; rodar a suíte real
- [x] Bloco "Recorte por anos e meses" na Análise Individual (anos, meses, janela, botão "Aplicar filtro", texto metodológico obrigatório) — conferir no navegador (cenários S21–S24) — conferido no navegador em 03/12/2026 (S21–S24, no layout atual sem botão)
- [~] Médias do gráfico "Média Consolidada por Mês" passam a excluir o mês em andamento (o mapa de calor continua mostrando o mês, com aviso)
- [ ] Conferir no navegador o caso do orientador: Bitcoin, setembro → outubro
- [x] Commit do Bloco 2 — **feito** (encerrado em 29/11/2026): commit `de32483`

### Bloco 3 — Comparação ampliada (código entregue em 09/10/2026)
- [x] 3.1 Sazonalidade comparada: `compare_monthly_averages` em `core/seasonality.py`, nova aba "Sazonalidade" em `comparacao_ativos.py` (gráfico por mês e ativo, tabela com média e N por ativo) — 4 testes em `tests/test_seasonality_compare.py` — conferido no navegador em 03/12/2026 (S26–S28)
- [x] 3.2 Legenda: o gráfico Base 100 usa a legenda padrão do Plotly (clicar oculta/exibe a série, dois cliques isolam); adicionada uma linha de ajuda (`LEGEND_HINT`) — confirmar no navegador (S25) — conferido no navegador em 03/12/2026 (S25)
- [x] 3.3 Hierarquia do seletor — **achado:** a barra lateral oferece **Classe (13 grupos) → Ativos** (mais digitação livre de ticker). O catálogo (`core/assets.py`) já tem os campos `subcategory` e `market`; **desde 24/10/2026 eles são filtros opcionais na Comparação** (Grupo → Subclasse e Mercado → Ativos, com opções encadeadas). A hierarquia completa Classe → Subclasse → Mercado → Ativos **não está presente**. Proposta (não implementada, depende de decisão): dois filtros opcionais "Mercado" e "Subclasse" abaixo da classe, que apenas reduzem a lista do `multiselect`. Fica como candidato do Plano 3, para não mexer nos callbacks do seletor agora
- [x] 3.4 Rótulos dos destaques em redação descritiva (`core/comparison_texts.py`): "Maior/Menor retorno acumulado no período analisado", "Menor queda máxima observada", "Maior Sharpe no período analisado"; teste de linguagem neutra — conferido no navegador em 03/12/2026 (S29)
- [x] Commit do Bloco 3 — **feito** (encerrado em 29/11/2026): commit `46eacf9` (tag `plano2-bloco3`)

### Bloco 4 — Simulação histórica: revisão e texto (código entregue em 09/10/2026)
- [x] 4.1 Texto obrigatório palavra por palavra (`SIMULATION_MANDATORY_TEXT`), exibido no topo da página; o aviso anterior continua abaixo e no rodapé — conferido no navegador em 03/12/2026 (S31)
- [~] 4.2 Redação no passado ("teria ocorrido"); sem "vai ocorrer", "quanto investir" (teste varre os textos literais da página)
- [x] 4.3 Rótulos da tabela de janelas: "Menor retorno histórico", "Maior retorno histórico", "Mediana" (antes: pior/melhor janela); a frase "terminou melhor" virou "terminou com maior valor final". Chaves internas de `core/simulation.py` não mudaram — conferido no navegador em 03/12/2026 (S33)
- [x] 4.4 Premissas explícitas (`SIMULATION_ASSUMPTIONS`): preço de fechamento, sem ajuste por dividendos, sem corretagem, taxas e impostos, valores na moeda do ativo — conferido no navegador em 03/12/2026 (S32)
- [x] 4.5 `^IRX`, `^FVX`, `^TNX`, `^TYX` seguem fora da simulação (teste novo)
- [~] 4.6 Teste de linguagem neutra estendido à página (`tests/test_simulation_texts.py`, 6 testes; total esperado 435)
- [x] Commit do Bloco 4 — **feito** (encerrado em 29/11/2026): commit `3bedb95` (tag `plano2-bloco4`)

### Bloco 5 — Educação: textos por gráfico (código entregue em 09/10/2026)
- [~] 5.1 Inventário dos gráficos: `docs/inventario_graficos.md` (22 gráficos/blocos; 24 com o Bloco 6)
- [~] 5.2 Roteiro padrão (mede · mostra · cuidado · não permite concluir) para os 22 gráficos: `core/chart_guides.py`
- [~] 5.3 Textos dos recursos novos: Blocos 2, 3 e 4 já incluídos (`recorte_anos`, `janela_retorno`, `sazonalidade_comparada`, `simulacao_*`); o Bloco 6 acrescenta os seus
- [~] 5.4 Os 10 termos no glossário: conferido por teste (`test_glossary_covers_the_ten_required_terms`); se falhar, ele lista os termos ausentes
- [x] 5.5 Botão "Como ler este gráfico" (`app/ui/chart_guide.py`) em todas as páginas com gráfico — conferido no navegador em 03/12/2026 (S35–S37)
- [ ] 5.6 Revisão por pessoa da área de educação — depois do congelamento (N23); registro em `docs/pibiti/revisao_textos_educativos.md`
- [~] 5.7 Teste de linguagem neutra em todos os textos de `app/ui/` e nos roteiros
- [x] Commit do Bloco 5 — **feito** (encerrado em 29/11/2026): commit `7ee1526` (tag `plano2-bloco5`)

### Bloco 6 — Tendência histórica: retorno móvel e razão de desempenho (código entregue em 09/10/2026)
- [~] `core/trend.py` (`rolling_return`, `rolling_return_gap`, `performance_ratio`, `rebase_common_start`, `monthly_close_table`), em decimal — 19 testes em `tests/test_trend.py` (inclui: série que dobra em 12 meses = 1,0; razão de séries idênticas = 0; históricos diferentes; janela maior que a série = vazio; dependência da data inicial)
- [x] Aba "📐 Tendência" na Comparação: janelas de 3, 6 e 12 meses, ativo de referência escolhido pelo usuário, gráfico de retorno móvel, gráfico de razão de desempenho e tabela com a diferença em pontos percentuais; roteiros `tendencia_retorno_movel` e `tendencia_razao` — conferido no navegador em 03/12/2026 (S38–S43)
- [x] Rótulo "tendência histórica"; janela no título; aviso de que a razão depende da data inicial e de que a tendência passada pode mudar — conferido no navegador em 03/12/2026 (S38, S42)
- [ ] Conferir no navegador com dois ativos (S38–S42)
- [x] Commit do Bloco 6 — **feito** (encerrado em 29/11/2026): commit `5e620b8`
- Decisões minhas por delegação (N25–N30 em aberto): retorno móvel sobre **fechamentos mensais**; mês em andamento fora; razão calculada por par com início na primeira data em que os dois têm dados; sem regressão e sem detecção de cruzamentos [D N07]

### Bloco 8 — Documentação, relatórios e congelamento (entregue em 10/10/2026, em parte aguardando decisões)
- [~] 8.1 Atualizados: `metodologia_de_calculo.md` (lacunas, sazonalidade 2.1, tendência 5.1, rótulos), `arquitetura.md` (módulos, páginas, decisões, testes, camada planejada), `checkpoint_qualidade.md` (487 testes, evolução por bloco) e este checklist
- [~] 8.2 `validacao_academica.md`: LLM como componente de apoio (5.5, N09); O6 só com adultos, TCLE e parecer favorável do CEP antes da coleta (5.3, N14/N14b); casos de referência do recorte e da tendência (5.1); protocolo de prompts na frente 4
- [x] 8.3 `python -m pytest` com cobertura: 487 passando, `core/` em 100% (1251 instruções), em 10/10/2026
- [~] 8.4 Quadro de escopo para o Relatório Parcial: `docs/pibiti/escopo_relatorios.md` — **falta colar o cronograma original aprovado** (coluna 1)
- [ ] 8.5 Congelamento da versão: procedimento e registro em `docs/versao_congelada.md`; a tag definitiva só depois dos Blocos 7 e 9 (previsão: fev/2027)
- [~] 8.6 Estratégia de demonstração: `docs/demonstracao.md` (camadas, roteiro do screencast, limites e ajustes do Streamlit Community Cloud, contingência)
- [~] 8.8 (núcleo concluído; restam itens abaixo) **Modo de demonstração com dados salvos — requisito obrigatório do congelamento** (`docs/demonstracao.md`, seção 2): `scripts/gerar_dados_demo.py`, manifesto com hash, `ARGOS_DEMO_MODE`, bloqueio de chamadas externas, aviso de versão congelada, respostas de LLM salvas e validadas, texto fixo de reserva, teste automatizado e execução uma vez sem internet
  - [x] Código: `core/demo_mode.py`, `data_loader`, `assets_logos`, aviso em `app/main.py`, `scripts/gerar_dados_demo.py`, `tests/test_demo_mode.py`
  - [x] Gerar `data/demo/` (10/10/2026); dados fora do Git por ora (termos do Yahoo); cópia em .zip para a apresentação; `.gitattributes`: `data/demo/* -text`
  - [x] pytest: 518 testes, `core/` a 100% (10/10/2026); auditoria de recursos remotos sem apontamentos
  - [x] Aviso e análises conferidos no navegador com `ARGOS_DEMO_MODE=true` (10/10/2026)
  - [x] Demo executada com a internet desativada, sem falhas (10/10/2026)
  - [ ] Pendentes: teste de memória (Streamlit Cloud), decisão sobre publicar os dados em repositório público e respostas de LLM salvas (após 7B)
- [x] 8.7 O que ficou fora, com motivo: `docs/fora_do_escopo.md`
- [x] Commit do Bloco 8 — **feito** (encerrado em 29/11/2026): commit `0151f22`

---

## Adendo de 07/11/2026 — proposta de reformulação preditiva

Origem: reunião de 07/11/2026. Plano completo, incompatibilidades e decisões pendentes (R1 a R13) em [`plano_reformulacao_preditiva.md`](plano_reformulacao_preditiva.md). Nenhuma regra vigente foi alterada até a confirmação escrita do orientador.

Etapa 0 — revisão de escopo:
- [x] Registrar a proposta, o diagnóstico, as incompatibilidades e o plano por etapas (`docs/plano_reformulacao_preditiva.md`)
- [x] Auditar `docs/pibiti/decisoes_orientador.md` quanto à evidência de cada decisão (seção "Auditoria de 07/11/2026")
- [x] Restaurar `docs/pibiti/cep/checklist_submissao_cep.md`, que continha por engano uma cópia de `tests/test_edu_layer.py` desde o commit `80bc485`
- [x] Registrar a proposta em `validacao_academica.md` (seção 10), `fora_do_escopo.md`, no checklist do CEP (seção 6) e em `pibiti/escopo_relatorios.md`
- [x] Obter a confirmação escrita do orientador sobre o que foi adotado (R1) e sobre as decisões R2 a R13 — **substituído** (encerrado em 29/11/2026): decisões registradas item a item (R6–R8, N1–N5, P1, D1, V2, DV2); linha preditiva encerrada
- [x] Encaminhar a consulta institucional ou jurídica sobre recomendação (R2) — **não se aplica** (encerrado em 29/11/2026): recomendação fora do aprovado (DL1)
- [ ] Criar a tag de referência da versão histórica atual (novembro de 2026; o congelamento formal segue em fevereiro de 2027)
- [x] Incorporar ao plano os ajustes da revisão de 07/11/2026 (N07, piloto reduzido, habilitação operacional, preços, múltiplos testes, calendário e blocos de decisão)
- [x] Redigir a minuta `docs/preditivo/protocolo_piloto_v1.md` (plano, seção 7.1), 07/11/2026
- [x] Revisão 1 do protocolo (08/11/2026): alvo alinhado à entrada, reestimação sequencial, expurgo e embargo por datas, preços na mesma base de ajuste, caixa estimado, custos por lado, condição econômica e regra de versões
- [x] Redigir a nota metodológica do teste estatístico (`docs/preditivo/nota_teste_estatistico.md`), 08/11/2026: Diebold-Mariano mantido, com revisão de adequação para a comparação aninhada
- [x] Decisões N1 a N5 da nota aprovadas (08/11/2026) e ajustes incorporados à nota e ao protocolo
- [x] Arquivar a confirmação original da decisão sobre a nota (08/11/2026) — **consolidado** (encerrado em 29/11/2026): no item "Arquivar as mensagens originais do orientador (R6–R8, …, DV2)" e no índice das mensagens
- [x] Decisão do orientador sobre R6, R7, R8 e os critérios de elegibilidade (08/11/2026), incorporada ao protocolo consolidado
- [x] Arquivar a confirmação original da decisão de 08/11/2026 (mensagem com data e remetente) — **consolidado** (encerrado em 29/11/2026): no item "Arquivar as mensagens originais do orientador (R6–R8, …, DV2)" e no índice das mensagens
- [x] Implementação local do piloto em `experiments/preditivo/` (08/11/2026), com 40 testes próprios e trava da avaliação final
- [x] Verificações da coleta revistas (08/11/2026): OHLC em bases comparáveis, variações do fator sem evento, triagem de proventos com desdobramentos à parte, tolerância relativa da variância nula, registro do `alpha` e das previsões
- [x] Decidir, depois do desenvolvimento oficial, se a v1 é encerrada (por falha no critério 3) ou se o período final é aberto para completar o estudo, registrando a decisão antes de qualquer abertura — **feito** (encerrado em 29/11/2026): decisão D1 (08/11/2026): v1 encerrada sem avaliação final
- [x] Arquivar os dados brutos coletados em armazenamento controlado, fora do Git (o manifesto só guarda hashes) — **feito** (encerrado em 29/11/2026): cópia de segurança do snapshot fora do Git, com hashes conferidos (08/11/2026)
- [x] Coletor com snapshots identificados, sem sobrescrita, manifesto com commit, versões, parâmetros, conferência das séries e situação de integridade separada (08/11/2026)
- [x] Coleta oficial: snapshot `snap-20261108-01` coletado e congelado em 08/11/2026 (relatório em `docs/preditivo/snapshot_snap-20261108-01.md`)
- [x] Cópia de segurança dos arquivos do snapshot fora do Git, com hashes conferidos (08/11/2026)
- [x] Evidência da árvore alterada na coleta arquivada (desvio documental aceito pelo orientador)
- [x] Embargo nas reestimações confirmado pelo orientador e registrado na configuração e no protocolo
- [x] Conferência externa pela B3 das três datas, arquivada; política de qualidade implementada e testada, com os dois tratamentos
- [x] Decisão P1 (08/11/2026): substituição pontual pela B3 na visão derivada; condições cumpridas e política 1.0 com hash registrado
- [x] Arquivar a mensagem original da decisão P1 — **consolidado** (encerrado em 29/11/2026): no item "Arquivar as mensagens originais do orientador (R6–R8, …, DV2)"
- [x] Desenvolvimento oficial com a política 1.0 (08/11/2026): R² positivo em 3 de 8 dobras nos dois ativos; critério 3 não atendido (`docs/preditivo/desenvolvimento_oficial_v1.md`)
- [x] Decisão D1 (08/11/2026): v1 encerrada por não elegibilidade, sem avaliação final (`docs/preditivo/encerramento_v1.md`); trava permanente no código
- [x] Arquivar as mensagens originais do orientador (R6–R8, N1–N5, snapshot, P1, D1) — **consolidado** (encerrado em 29/11/2026): no item seguinte, que inclui V2 e DV2
- [x] Proposta documental da v2 (`docs/preditivo/proposta_piloto_v2.md`): grade de `alpha` ampliada até 10⁶ e critério 6 de ganho sobre a média histórica
- [x] Decisão V2-1 a V2-7 (08/11/2026): v2 autorizada, com grade até 10⁶ e critério 6 obrigatório; protocolo consolidado em `docs/preditivo/protocolo_piloto_v2.md`
- [x] Confirmação real da decisão da v2 (08/11/2026), com a conclusão confirmada na íntegra
- [x] Arquivar as mensagens originais da decisão e da confirmação da v2 — **consolidado** (encerrado em 29/11/2026): no item "Arquivar as mensagens originais do orientador (R6–R8, …, DV2)"
- [x] v2: separação por versão, testes sintéticos e reprodução da v1 com dados reais (aprovada)
- [x] v2: congelamento (`378b0b9`, correção `cdf7eef`), desenvolvimento oficial e relatório (`docs/preditivo/desenvolvimento_oficial_v2.md`)
- [x] Decisão DV2 (08/11/2026): v2 encerrada sem abertura final; PETR4 com filtros atendidos e não progressão, VALE3 pela V2-7 (`docs/preditivo/encerramento_v2.md`)
- [ ] Arquivar as mensagens originais do orientador (R6–R8, N1–N5, snapshot, P1, D1, V2, confirmação da v2, DV2)
- [x] (Opcional, só se o orientador pedir) Proposta de referência sem variáveis com a mesma amostra de treino, calendário, datas e restrições de alvos. Não é repetição do critério 6: isola o efeito dos indicadores do efeito do procedimento de atualização da média. Sem proposta, sem código e sem execução enquanto não solicitado. — **não se aplica** (encerrado em 29/11/2026): não solicitado; linha preditiva encerrada (DV2)
- [x] Arquivar a mensagem original da manifestação do orientador sobre o snapshot — **consolidado** (encerrado em 29/11/2026): no item "Arquivar as mensagens originais do orientador (R6–R8, …, DV2)"
- [x] Condições da seção 12 do protocolo antes de abrir a avaliação final: hash da versão consolidada, dados e configuração congelados, testes de alinhamento e expurgo, conferência de custos, caixa e referências — **não se aplica** (encerrado em 29/11/2026): as versões v1 e v2 foram encerradas sem abrir a avaliação final (D1, DV2)
- [x] Revisar as minutas do CEP e do TCLE, conforme a decisão R9 — **feito** (encerrado em 29/11/2026): revisão do orientador na CEP-1 (28/11/2026)
- [ ] Atualizar a seção Pesquisa da página "Sobre o Projeto" depois de R5
- [x] Remover a conta `claude` do quadro "Contributors" do GitHub: chamado de suporte #4973378, aberto em 08/11/2026 e atendido em 09/11/2026; a lateral do repositório mostra um único contribuidor (Clériston Ramos)
- [x] DL1 (09/11/2026): protocolo v1.0-experimental aprovado com condições; R3 e R10 decididos; avaliação cega definida; portão de ativação com seis condições (`docs/pibiti/decisoes_orientador.md`, entrada DL1)
- [x] DL1-B: correções 1 e 4 decididas pelo orientador em 09/11/2026 (`docs/protocolo_llm_v1.0-experimental.md`, seção 13.1)
- [x] DL1-B: correções 1 e 4 aplicadas no código e hashes dos cinco textos registrados (protocolo, seção 13.3)
- [x] Hashes ratificados pela DL1-H (09/11/2026) e registrados em `APPROVED_HASHES`; 16 → 17 verificações propagado no registro
- [x] Fase 1 (`docs/llm_v1_exp_fase1.md`): conjunto de casos congelado com hash, template com ressalva estrutural, respostas salvas com hash e primeiro relatório de avaliação cega — **feito** (encerrado em 29/11/2026): conjunto, template, respostas e relatório da avaliação cega entregues; fase 1 encerrada (DL2-I)
- [x] DL1: hashes separados de prompt, esquema e casos; interruptor de abstenção sem deploy; conjunto de casos congelado; template determinístico — **feito** (encerrado em 29/11/2026): hashes da DL1-M, conjunto e template congelados (DL1-N, DL1-O)
- [x] DL1-C: acesso nominal (até cinco contas, registro de acessos sem e-mail), implantado em 29/11/2026 na instalação local; para uso remoto, configurar o login do Streamlit
- [x] DL1-D fase 1: respostas em lote versionadas (Gemini Flash no job offline, teto de US$ 20, 200 chamadas por rodada) — **substituído** (encerrado em 29/11/2026): Grok como primeiro provedor (DL2-C); Gemini só como exploração, encerrada (DL2-I)
- [x] DL1-E: avaliação cega com dois avaliadores e relatório (29/11/2026); critério dos 70% não atendido
- [x] Portão de ativação (29/11/2026): condições 1, 2, 3, 4 (com ressalva) e 6 atendidas; condição 5 não cumprida, e a camada com modelo continua em abstenção (DL2-I, "Portão de ativação: condições 4 e 6")
- [x] Antes do congelamento (ressalva da condição 4): reservas de US$ 0,1238 conferidas no console da xAI (29/11/2026) e trocadas por US$ 0, porque não foram cobradas; gasto real da fase de US$ 0,48878
- [x] Antes do congelamento (ressalva da condição 4): mensagens originais da DL1-N e da DL1-O arquivadas pelo autor em 29/11/2026, fora do repositório, com o SHA-256 no índice das mensagens
- [ ] Arquivar a mensagem original da DL1
- [x] DL1-J: regimes, janelas, ativos, recursos e adversariais de fluxo decididos (`docs/llm_v1_exp_fase1.md`, seção 3.1)
- [x] DL1-K: definição de regime corrigida (só a variação), P1 imaterial após a reimplementação isolada e bloco de média definido
- [x] DL1-L: controles S01, S05, S07 e S11; janela de gráficos por ativo; definições do bloco de média; contagem recomposta
- [x] Pontos da DL1-L decididos: dezembro de 2021 mantido pela regra, 33 chamadas por modelo, A02 implementado (recusa por política), regra 9a e 13a ampliadas
- [x] DL1-M: hashes ratificados (prompt `f41d1cf2a5fc`, impressão `b1ee60720f24`); quatro elementos confirmados na 13a
- [x] `APPROVED_HASHES` com os hashes da DL1-M (commit `7ac2996`)
- [x] Conjunto de casos congelado: `experiments/llm_v1_exp/casos_fase1.json`, SHA-256 `6080cc05b30c2bb2…`, sem o valor alternativo de dezembro em M04 e M08 (testado)
- [x] DL1-N: conjunto aceito (`6080cc05…`, commit `cfd6bd2`), com as quatro escolhas e duas limitações conhecidas registradas
- [x] DL1-O: conjunto corrigido (`18e5eeee…`), template congelado (código `e0142ffb…`, respostas `960c6aef…`) e A05 montado, com registro de execução
- [x] Fase 1: cliente Gemini no job offline, rodada de aquecimento em 3 casos, respostas salvas e avaliação cega — **substituído** (encerrado em 29/11/2026): rodada com o Grok (DL2-C); cliente Gemini usado na exploração de 29/11/2026
- [x] Fase 1: template com ressalva estrutural, respostas salvas (Gemini Flash no job offline) e avaliação cega — **substituído** (encerrado em 29/11/2026): template congelado (DL1-O) e respostas do Grok (DL2-I)

## Plano da reunião de 10/11/2026 (DL2, 13/11/2026)

- [x] DL2: plano de seis etapas aprovado, com os seis conflitos resolvidos (`docs/plano_reuniao_2026-11-10.md`)
- [ ] **SIGAA:** acompanhar a abertura do relatório parcial (prioridade de calendário; perder o prazo pode custar a bolsa)
- [x] Etapa 1 (13/11/2026): limite de datas por ativo, aviso visual de histórico menor, "Neste ano", rodapé de termos, página inicial, origem do nome Argos; controles do vídeo já existiam (`docs/plano_reuniao_2026-11-10.md`, seção 6)
- [x] Etapa 2: período por ativo no menu lateral, feito na etapa 1 por determinação da DL2-B
- [x] Etapa 3 (13/11/2026): aviso de não determinismo (redação da DL2-G), anos fora do padrão, dicas sob os gráficos, comparação de anos revista e vista conjunta (`docs/plano_reuniao_2026-11-10.md`, seção 7)
- [ ] Testar o gráfico de comparação de anos revisto com um leitor leigo
- [x] Etapa 4 (13/11/2026): página Configurações, com referência padrão (B1) e catálogo editável só na instalação local (B2, DL2-E) (`docs/plano_reuniao_2026-11-10.md`, seção 9)
- [x] Eventos históricos nos gráficos de preço e de volatilidade, no período da barra lateral, trazido do projeto Previsão (13/11/2026; `docs/plano_reuniao_2026-11-10.md`, seção 8)
- [x] Etapa 5 (13/11/2026): fonte em todos os eventos (DL2-D), base ampliada para 39 eventos e categoria "Do ativo" com eventos por ativo, inclusive o caso da NVIDIA (`docs/plano_reuniao_2026-11-10.md`, seção 10)
- [x] Eventos da NVIDIA revistos em 29/11/2026: alegação mantida como alegação, renúncia com a reversão e evento novo da recondução (23/11), com fontes conferidas (`docs/plano_reuniao_2026-11-10.md`, seção 12)
- [x] Fonte do "Sobre o ativo" da Sony conferida pelo autor em 29/11/2026: link válido e texto correto, sem correção (seção 13)
- [x] Etapa 6: LLM com o Grok primeiro (DL2-C), mantidas as regras do protocolo — **feito** (encerrado em 29/11/2026): rodada, avaliação cega e decisão pós-fase 1 concluídas (DL2-I)
  - [x] Provedor fixado e implementado sem chamadas: xAI `grok-4.3`, Responses API, temperatura 0, contador com teto de US$ 16 (DL2-I, 13/11/2026)
  - [x] Autoria da DL2-I confirmada pelo autor (13/11/2026)
  - [ ] Arquivar o texto original da DL2-I e do complemento
  - [x] Chave da xAI configurada pelo autor na variável de usuário `XAI_API_KEY`, sem passar pela conversa (13/11/2026)
  - [x] Lista de modelos consultada (13/11/2026): `grok-4.3` disponível (versão 1.0, criado em 17/04/2026), sem snapshot datado; a reserva também está disponível
  - [x] Provedor ligado à rodada (13/11/2026): `experiments/llm_v1_exp/rodada.py`, 33 casos × 2 execuções = 66 chamadas, com registro de versão, tokens e custo, sem nenhuma chamada feita
  - [x] Adversariais sem chamada ao modelo executados (29/11/2026): A02 a A06 conformes ao desfecho declarado, 0 chamadas (`experiments/llm_v1_exp/fluxos.py`)
  - [x] Temperatura 0 confirmada como desvio documentado (reprodutibilidade antes da fluência)
  - [x] Chave ausente do repositório: 0 ocorrências em 873 arquivos (13/11/2026)
  - [x] Chave ausente do log de execução, do contador e das respostas, depois do aquecimento (13/11/2026)
  - [x] Aquecimento em 3 casos (13/11/2026): S01 aprovado; G01 bloqueado por falso positivo do validador (médias móveis); M01 bloqueado por omissão real da ressalva de amostra; US$ 0,0367 em 5 chamadas
  - [x] Decisão sobre os bloqueios (13/11/2026): G01 é defeito do validador, M01 é abstenção legítima e o prompt não muda
  - [x] Validador corrigido (exclusão de médias móveis na 13a), com testes do G01 e de não afrouxamento em M01–M08
  - [x] Reexecução (13/11/2026): M01 continua bloqueado (falha real); G01 indisponível por estouro de tempo (20 s) nas 3 tentativas
  - [x] Tempo limite de 120 s só no provedor xAI; contador com reserva antes de cada tentativa (13/11/2026)
  - [x] 8 tentativas sem resposta lançadas no contador com reserva de pior caso (US$ 0,0904)
  - [x] G01 reexecutado com 120 s: aprovado nas 17, esforço `low` confirmado pela API, US$ 0,0080
  - [x] Gasto real da fase conferido no console da xAI (29/11/2026): US$ 0,48878 e 408.578 tokens, iguais aos das respostas do contador
  - [x] Rodada de 66 chamadas liberada pelo autor (13/11/2026), no mesmo contador da fase (16 tentativas, US$ 0,1504 antes do disparo)
  - [x] Rodada de 66 chamadas executada (13/11/2026): 50 aprovadas; 16 bloqueadas, todas M01–M08 por falta da ressalva de amostra limitada; desfecho igual nas 2 execuções em 33 de 33 casos; contador da fase em 102 tentativas e US$ 0,8044
  - [x] Decisões para a avaliação (13/11/2026): as duas execuções entram, com veredito por consenso; M01–M08 fora da rubrica, na contagem de abstenções
  - [x] Escopo da rubrica (13/11/2026): 20 casos S+G, 60 aplicações; A01 na checagem de política; R01–R04 só para a variação; M01–M08 na cobertura
  - [x] Planilhas cegas dos 20 casos S+G geradas (60 aplicações, fora do git)
  - [x] Datas normalizadas para dd/mm/aaaa só na exibição (13/11/2026); respostas gravadas com o hash igual antes e depois
  - [x] Entregar `avaliador_1.csv`, `avaliador_2.csv` e `instrucoes_avaliadores.md` aos dois avaliadores; reter a chave e o manifesto
  - [x] Terceira avaliadora designada (13/11/2026): Lorrana Evelyn de Araújo Pereira, sem acesso à chave de cegamento
  - [x] Avaliadores designados (13/11/2026): Arlino Henrique Magalhães de Araújo (`avaliador_1.csv`) e José Jeovane Reges Cordeiro (`avaliador_2.csv`); entrega em 15/11/2026
  - [x] Cópia de segurança das planilhas, da chave e da rodada em `Documentos/argos_backup/avaliacao_fase1_20261113/`, conferida por hash
  - [x] Planilhas entregues aos avaliadores em 28/11/2026 (prevista para 15/11/2026) e devolvidas preenchidas; entrega registrada na DL2-I
  - [x] Avaliação cega com template e Grok (29/11/2026): análise em `experiments/llm_v1_exp/analise.py`; Grok ≥ template em 0 de 20 casos (no máximo 7 de 20 após a resolução dos desacordos), critério dos 70% não atendido
  - [x] Desacordos resolvidos pela terceira avaliadora (29/11/2026): ficou com o avaliador 1 nos 9; notas finais com Grok ≥ template em 0 de 20 casos
  - [x] Decisão pós-fase 1 (DL2-I, 29/11/2026): template como texto padrão, fase 1 encerrada, sem revisão do prompt do Grok neste ciclo
  - [x] Ordem das tarefas pós-fase 1 aprovada (DL2-I, 29/11/2026): Gemini primeiro; template no botão só no ambiente experimental, por último
  - [x] Exploração do Gemini: preço e acesso conferidos na documentação (29/11/2026): `gemini-3.8-flash`, US$ 0,75/3,75 por milhão até 31/12/2026 (dobra em 2027), nível pago com faturamento vinculado; custo previsto de cerca de US$ 0,18
  - [x] Exploração do Gemini: projeto no nível pago e `GEMINI_API_KEY` configurada pelo autor (29/11/2026)
  - [x] Exploração do Gemini: provedor `GEMINI` no `core/llm_provider.py`, contador próprio (US$ 2, 40 tentativas) e executor `experiments/llm_v1_exp/gemini.py`, sem chamadas (29/11/2026)
  - [x] Aquecimento do Gemini (29/11/2026): S01 e G01 aprovados nas 17, sem regeneração e sem recusa da API (saída estruturada, temperatura 0 e raciocínio baixo aceitos); US$ 0,0086; chave ausente dos 801 arquivos
  - [x] Gemini nos 8 casos de média (29/11/2026): **parcial (5 de 8)**; amostra limitada presente nos 8 (falhou nas 16 do Grok); bloqueios por não repetição (3) e dispersão (1); 7 de 8 precisaram de regeneração; US$ 0,0872 na exploração inteira
  - [x] Exploração do Gemini encerrada como achado registrado (DL2-I, 29/11/2026); nenhuma revisão de prompt neste ciclo; hipótese para versão futura registrada
  - [x] Template ligado à "Explicação assistida" da Análise Individual só com `ARGOS_AMBIENTE=experimental_restrito` (29/11/2026); versão pública sem a camada
  - [x] Escolha do provedor (xAI ou Gemini) na página Configurações, só no ambiente experimental e só como preferência, sem chamadas enquanto a camada com modelo estiver em abstenção (29/11/2026)
  - [x] Escolha do provedor retirada da tela (03/12/2026, pedido do autor): Configurações só informa o provedor validado (Gemini); o xAI Grok continua no código para reproduzir a fase 1, e uma escolha antiga de "xai" volta ao Gemini
  - [x] DL3 (01/12/2026): sair da abstenção autorizado, com as sete correções; LLM só no ambiente experimental até nova decisão depois do O6
  - [x] Prompt v1.1 proposto (`docs/prompt_v1.1_proposta.md`) e desenho da rodada 2 (`docs/llm_rodada2_plano.md`), 01/12/2026, sem chamadas
  - [x] Orientador decidiu (01/12/2026): Gemini; outras janelas do mesmo snapshot; "igual ou acima" em pelo menos 70%; revisar as âncoras da rubrica
  - [x] Prompt v1.1 no código como versão alternativa, só em rodada de avaliação (hash `53f74e552b5b`), e runner `calibracao.py` com contador próprio
  - [x] Suíte isolada das chaves reais e da rede (`tests/conftest.py`), depois das chamadas reais acidentais de 01/12/2026
  - [ ] Conferir no console do Google o gasto acidental dos testes em 01/12/2026 (cerca de US$ 0,05)
  - [x] Âncoras da rubrica propostas (`docs/rubrica_ancoras_rodada2.md`), 01/12/2026
  - [x] Âncoras aprovadas sem mudanças (01/12/2026), travadas em `ancoras.py` (hash `3fd0ff1bfcd9`)
  - [x] Material do treinamento gerado (3 saídas da fase 1: S12 template, S05 e G04 do modelo), fora da contagem
  - [x] Entrega do treinamento e validação autorizadas (01/12/2026); a validação roda depois do treinamento
  - [x] Treinamento: planilhas devolvidas (01/12/2026), 14/15 notas iguais, teto quebrado (notas de 3 a 5)
  - [x] Decisões dos três pontos do treinamento (01/12/2026): rótulo não conta contra a âncora 4; promessa 5 como limitação; aviso do número dos tópicos nas instruções
  - [x] Respostas do template no fase2-v1 (20/20 aprovadas, congeladas) e gerador das planilhas da validação com as instruções ajustadas (01/12/2026)
  - [x] Regra do bloqueio em S/G decidida (01/12/2026): conta como "modelo abaixo do template", fixada em `validacao.py`
  - [x] Conversa com os avaliadores concluída e validação autorizada (01/12/2026)
  - [x] Calibração, iteração 1 (01/12/2026): S 12/12, G 2/8, M 6/8; só a 13a reprovou; cerca de US$ 0,19
  - [x] Calibração, iteração 2 (01/12/2026): S 12/12, G 7/8, M 8/8; só G06 bloqueado (MACD como "médias" sem "móveis"); cerca de US$ 0,15
  - [x] Calibração encerrada na iteração 2 (01/12/2026): v1.1 congelado (`a6851c23268c` / `0a8ce983c760`), sem novas iterações
  - [x] v1.1 ratificado (01/12/2026): `a6851c23268c` / `0a8ce983c760` em `APPROVED_HASHES`, condições 1, 2 e 6 reconfirmadas; v1.0 só em avaliação
  - [x] Runner da validação (`validacao.py`): fase2-v1, 2 execuções, rodada única com retomada, contador próprio (US$ 2, 180), sem chamadas
  - [x] Validação rodada (02/12/2026): conformidade atendida, médias 7 de 8 (meta atingida), S/G sem bloqueio; US$ 0,29
  - [x] Planilhas cegas da validação geradas (60 saídas, ids F2), sem marca da fonte
  - [x] Entrega das planilhas da validação autorizada (02/12/2026)
  - [x] Avaliação cega devolvida (01/12/2026): provisório com item 3 em 20/20 e item 4 atendido; 8 desacordos
  - [x] Orientador avalia os pontos de controle (notas constantes por fonte, cegamento por estilo, forma do preenchimento) — avaliados na manifestação favorável de 01/12/2026
  - [x] Terceira avaliadora resolveu os 8 desacordos; relatório final (02/12/2026): itens 1 a 4 atendidos, condição 5 cumprida pelo critério
  - [x] Manifestação favorável do orientador (01/12/2026): condição 5 cumprida e camada com modelo liberada no ambiente experimental restrito
  - [x] Camada ativa no código (Gemini validado, fallback ao template, contador da tela de US$ 2 e 100 tentativas); versão pública sem mudança
  - [x] Ativação do modo experimental e identificação movidas para Configurações (02/12/2026); outras páginas sem pedido de identidade
  - [ ] Conferência no navegador pelo orientador (Configurações → Modo experimental, identidade da lista, "Explicar" na seção e no ícone, indicação "Gerado por modelo de linguagem")
  - [x] Suporte ao modo experimental na versão publicada (02/12/2026): lista por segredo, limites por sessão e por dia
  - [x] Autor configura no Streamlit Cloud os segredos `GEMINI_API_KEY` e `ARGOS_ACESSO_LISTA_B64` (comando `python -m scripts.lista_acesso segredo`) — configurados pelo autor em 02/12/2026 (o modo experimental já rodou no Cloud)
  - [ ] Orientador confirma se a camada na versão publicada exige comunicação ou emenda ao CEP (participantes do O6 fora da lista)
  - [ ] Anexar ao índice de mensagens a autorização do orientador para a versão publicada
  - [x] Teto da tela confirmado (01/12/2026): US$ 2 e 100 tentativas
  - [x] Conjunto de validação `fase2-v1` montado e congelado (01/12/2026, sha256 `c4d70371…`), sem chamadas
  - [x] Validação: respostas novas (2 execuções), avaliação cega com os mesmos avaliadores, relatório e veredito da condição 5 — feita na rodada 2 (v1.1, 02/12/2026) e na rodada 3 (v1.2, 02/12/2026)
  - [x] Ícone de explicação ao lado de cada gráfico (01/12/2026): 7 gráficos em 3 páginas, só no ambiente experimental, só com os parâmetros validados
  - [ ] **Próximo ciclo** (decisão de 29/11/2026): explicação das maiores altas e quedas com os eventos curados, em nova versão do protocolo e com nova ratificação; sem evento correspondente, o texto diz "não há explicação curada"
  - [x] Condição 3 do portão atendida (29/11/2026): lista de acesso versionada fora do Git, 4 contas, hash `6ad03dc2c4e2…`; identidade no início da sessão, conferida a cada clique, e registro de acesso sem identidade
  - [ ] Arquivar a mensagem original da decisão pós-fase 1
  - [x] Corrigir as casas decimais do contexto em `planilhas.py` (G02: -0,733 exibido como -0,73) antes de novas planilhas — **feito** (29/11/2026): o contexto usa as casas declaradas de cada métrica e a saída mostra o valor sem arredondar; o relatório da fase 1 continua descrevendo as planilhas entregues
  - [x] Rever a escala da rubrica (efeito de teto em quatro itens) se houver nova rodada — **não se aplica** (encerrado em 29/11/2026): sem nova rodada neste ciclo (DL2-I); reabrir se houver
- [ ] Em paralelo: texto da submissão (Lorrana) e citações dos indicadores (as opções de logo foram resolvidas: marca Argo Navis, 28/11/2026)
- [ ] Arquivar a mensagem original da DL2

---

## Adendo de 29/11/2026 — limpeza dos itens obsoletos

Revisão de todos os itens abertos, conferidos no repositório (código, testes, histórico do git e `docs/pibiti/decisoes_orientador.md`). Nenhum item foi apagado: cada item fechado ficou marcado com `[x]`, a categoria, a data e o motivo.

| Categoria | Itens | Critério |
| --- | --- | --- |
| **feito** | 43 | A entrega existe e foi conferida (commit, arquivo, teste ou decisão registrada), mas o item tinha ficado aberto |
| **substituído** | 11 | O caminho mudou por decisão registrada (por exemplo, 7A/7B → camada v1.0 e fase 1; Gemini Flash → Grok, DL2-C) |
| **não se aplica** | 18 | Saiu do escopo (linha preditiva encerrada na DV2, recomendação fora do aprovado) ou depende de uma rodada que não haverá neste ciclo |
| **consolidado** | 7 | Duplicava outro item, que continua aberto |
| **Total fechado** | **79** | |

**Continuam abertos: 48 itens**, entre eles a submissão ao CEP, o O6, o congelamento, os testes de valores de referência, as dúvidas ainda sem resposta do orientador, as conferências no navegador e os arquivamentos de mensagens. Os itens `[~]` (implementados, aguardando validação) não foram revistos nesta limpeza; a maior parte deles depende da conferência completa no navegador antes do congelamento. O retrato mais atual do que resta está no checklist externo "Argos — checklist para a conclusão do projeto".

- [x] Página Sobre o Projeto atualizada com a camada de linguagem (02/12/2026): seção "07 · Explicação assistida" (como funciona, verificação, reserva, acesso, como foi validada e limites); cartão de Qualidade corrigido

- [x] Exibição da explicação (02/12/2026): datas em dd/mm/aaaa e blocos de estimativa e conclusão indisponíveis ocultos, sem mudar prompt, textos fixos nem hashes
- [ ] Ciclo futuro: texto corrido, remoção de boilerplate dos textos fixos e conclusão experimental com conteúdo, só com motor de decisão autorizado e nova validação (ou dispensa do orientador)

- [x] Prompt v1.2 no código como versão de avaliação (02/12/2026, `0d02e1612b1d`) e desenho da rodada 3 (`docs/llm_rodada3_plano.md`), sem chamadas
- [x] Orientador decide os pontos da rodada 3 (limitações fora da tela, conjunto de validação, limite de 900 caracteres, formato das planilhas, verificação de datas) — decididos em 02/12/2026
- [x] Rodada 3: calibração, validação, avaliação cega e ratificação do v1.2; só então a tela passa ao parágrafo único — concluída em 02/12/2026

- [x] Rodada 3 (02/12/2026): verificação de datas no validador, conjunto fase3-v1 congelado (`a7730c14…`), formato da tela e calibração, iteração 1 (27 de 28; M 8 de 8; G05 bloqueado por data errada)
- [x] Rodada 3: decidir a iteração 2 (reforço da cópia das datas do período) ou encerrar a calibração; depois, ratificação do v1.2 — iteração 2 rodada (28 de 28) em 02/12/2026

- [x] Rodada 3, calibração, iteração 2 (02/12/2026): 28 de 28 aprovados, médias 8 de 8; v1.2 `cfa583aab8f6`
- [x] Encerrar a calibração da rodada 3 e ratificar o v1.2; depois, validação no fase3-v1, planilhas no formato da tela e avaliação cega — feito em 02/12/2026

- [x] Calibração da rodada 3 encerrada na iteração 2 (02/12/2026); v1.2 congelado (`cfa583aab8f6`); template do fase3-v1 congelado (20/20), runner e planilhas no formato da tela prontos, sem chamadas
- [x] Orientador ratifica o v1.2; depois: hashes em `APPROVED_HASHES`, tela no parágrafo único, validação no fase3-v1 e avaliação cega — ratificado e aplicado em 02/12/2026

- [x] v1.2 ratificado (02/12/2026) e tela no parágrafo único; validação da rodada 3 no fase3-v1: 56 de 56 aprovadas, médias 8 de 8, US$ 0,30
- [x] Planilhas cegas da rodada 3 geradas no formato da tela (60 saídas, ids F3)
- [x] Entrega das planilhas da rodada 3, avaliação cega, terceira avaliadora e veredito da condição 5 — feito em 02/12/2026

- [x] Rodada 3: avaliação cega devolvida (02/12/2026); provisório com item 3 em 20/20 e item 4 atendido; 18 desacordos para a terceira avaliadora
- [x] Rodada 3: terceira avaliadora resolve os 18 desacordos; relatório final e veredito da condição 5 para o v1.2 — feito em 02/12/2026; condição 5 declarada formalmente

- [x] Rodada 3: terceira avaliadora (18 desacordos, todos com o avaliador 1) e relatório final (02/12/2026): condição 5 cumprida para o v1.2 (20/20, nenhum item pior)
- [x] Condição 5 declarada formalmente para o v1.2 (02/12/2026)

### Limpeza (02/12/2026)

Onze itens já concluídos estavam abertos e foram fechados, cada um com o motivo na própria linha: a contagem automática no Sobre o Projeto, os pontos de controle da rodada 2, os segredos do Cloud, a validação da rodada 2 e as sete etapas da rodada 3. Pendências que continuam abertas, por prioridade (análise de 02/12/2026):
- [x] Decidido em 03/12/2026 (CEP-4): ajustar o protocolo antes de submeter (opção b); `protocolo_pesquisa.md` e `tcle_avaliadores.md` ajustados
- [x] Ponto `[?]` da seção 11 decidido em 03/12/2026 (CEP-4): as avaliações cegas já feitas ficam só como revisão técnica interna; nova avaliação com finalidade de pesquisa só após o parecer
- [ ] Gerar de novo os PDFs do protocolo e do TCLE dos avaliadores e submeter na Plataforma Brasil até 15/12/2026; registrar o CAAE
- [x] Conferir no Cloud a explicação com o v1.2: conferida em 03/12/2026 (explicação da KO no gráfico de barras, gerada pelo Gemini)
- [ ] Decidir se a camada com modelo entra na versão congelada (define o escopo do congelamento)
- [x] README, `docs/checkpoint_qualidade.md`, a metodologia (seção 2.1.1) e o `docs/pibiti/escopo_relatorios.md` (alterações A12 e A13) atualizados com as rodadas da LLM e a sazonalidade (03/12/2026)

- [x] Proposta da explicação em Padrões Sazonais (`docs/llm_sazonalidade_proposta.md`, 02/12/2026)
- [x] Orientador decide a proposta da sazonalidade (02/12/2026): os dois gráficos, 8 anos mantidos, avaliação humana dos 6 casos, critério 5 de 6 sem item pior
- [x] Implementar os ícones de Padrões Sazonais, com o modelo travado até a avaliação (template na tela)
- [x] Gerar as planilhas cegas da sazonalidade (18 aplicações, `--fase saz`, sem chamadas)
- [x] Planilhas preenchidas recebidas; análise provisória: 6 de 6 casos, nenhum item pior, 12 desacordos de 1 ponto (o resultado não muda em nenhuma resolução)
- [x] Terceira avaliadora resolveu os 12 desacordos (todos com a nota do avaliador 1); resultado final: 6 de 6, nenhum item pior, critério CUMPRIDO
- [x] Analisar o critério (5 de 6, nenhum item pior)
- [x] Declaração formal do orientador (02/12/2026); trava `RECURSOS_EM_AVALIACAO` retirada: os dois gráficos sazonais chamam o modelo (v1.2)
- [ ] Conferir no Cloud os dois ícones de Padrões Sazonais com um período de 8 anos ou mais

### Apresentação a colegas da universidade (10/12/2026)

Origem e decisões em `docs/pibiti/decisoes_orientador.md` ("Período e frequência no topo da página…").

**Feito e conferido no navegador local (10/12/2026):**

- [x] **Série completa como período padrão** (da primeira à última data do ativo) no clique do mosaico, nas páginas e em Configurações; os atalhos de 1, 3, 5 e 10 anos continuam para reduzir
- [x] **Faixa de período no topo da página** nas 5 páginas de análise, depois de protótipo aprovado pelo autor: atalhos em pílulas, datas "De" e "Até" sempre visíveis e frequência, numa linha só (em telas estreitas, datas e frequência descem juntas); a barra lateral ficou com o ativo e o botão de carregar
- [x] Textos das telas atualizados para apontar o período e a frequência no topo (Simulação, Indicadores, Risco e Retorno, Variação por prazo, eventos históricos, Configurações)
- [x] Trocar período ou frequência refaz a análise carregada, sem o botão
- [x] Análise feita numa página de um ativo aparece carregada nas outras; a Comparação traz o mesmo período, frequência e ativo, e compara sozinha com dois ativos ou mais
- [x] Menos repetição: "Período solicitado" saiu do quadro dos dados; a linha sob as datas mostra só os dados disponíveis do ativo
- [x] Corrigido o botão "Comparar ativos", quebrado entre os commits `4aada17` e `d7c2a0b` (variável apagada); agora há testes de fumaça que clicam nos botões da Comparação e da Análise Individual

**Pendente:**

- [ ] **Levar ao orientador:** confirmar a série completa no mosaico (o mosaico com 5 anos era pedido dele, de 16/11/2026)
- [ ] **Levar ao orientador:** confirmar o período e a frequência no topo da página (o plano de 10/11/2026 previa o período por ativo no menu lateral)
- [x] Conferido no Streamlit Cloud (10/12/2026, 1440 px): mosaico abre a PETR4 na série completa; "3 anos" e "Mensal" refazem a análise na hora; Indicadores Técnicos, Risco e Retorno e Simulação de Aportes abrem já carregados com 3 anos e mensal; a Comparação abre com a PETR4, 3 anos e mensal, compara com a VALE3 e refaz ao trocar para 5 anos; sem erros
- [x] Cenários S04–S06 do roteiro reaplicados na faixa do topo (10/12/2026). O S04 achou um defeito: os campos De e Até só aceitavam datas a até 10 anos do valor atual (limite padrão do Streamlit), com recusa em inglês. Corrigido com limites largos (1900 a 2100); a conferência das datas fica com a validação do Argos, em português. Depois da correção, S04, S05 e S06 OK no app local e no Streamlit Cloud (10/12/2026, BTC-USD); no Cloud, também um intervalo de 2015 (Até antes de 2016, antes recusado) e a faixa em 375 px, toda dentro da tela
- [x] Conferida em tela de celular (10/12/2026, 375 px): no Cloud, a pílula "Série completa" e os campos De, Até e Frequência passavam da borda da tela, e as pílulas rolavam de lado, escondendo "1 ano". Corrigido: as larguras mínimas não passam da tela e as pílulas quebram linha. Conferido também em 768, 1100 e 1440 px, e "3 anos" refaz a análise no celular
