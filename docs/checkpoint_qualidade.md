# Checkpoint de Qualidade e Testes — Fase 8

Referência: ata de 30/09/2026, item 15 ("Qualidade e testes").
Última execução registrada (10/12/2026): **1.681 testes passando; cobertura de `core/` em 100% (4.455 instruções)**; Python 3.13.15, Windows. O único aviso da execução é do próprio `coverage` (`CoverageWarning: no-ctracer`), porque a política de Controle de Aplicativo do Windows bloqueia o rastreador em C nesta máquina; ele não vem de nenhum teste. (Execuções anteriores: 29/11/2026, 1.520 testes, sem nenhum aviso; 10/10/2026, 487 testes.) Roteiro de conferência no navegador executado em 03/12/2026 (S01–S43), com pandas 3.0.5 (`pct_change` devolve `[nan, nan, nan]`, sem preencher lacunas): 40 cenários OK (alguns com ressalva cosmética); falha que incomoda em S03 e S28 (frequência semanal na sazonalidade, mesma causa) e em S18 (CSV no Excel em português), as duas corrigidas no mesmo dia (sazonalidade pelos fechamentos diários; CSV com ponto e vírgula, vírgula decimal e BOM), assim como as ressalvas cosméticas (S05, S06, S08, S09, S11, S12, S30); detalhes em `docs/roteiro_conferencia_navegador.md`, seções 2 e 4.
(mínimo exigido: 80%; meta do projeto: manter próximo ou acima de 95%).

> Este documento é um checkpoint, não um relatório automático. Reexecute
> `python -m pytest` a cada fase e atualize a coluna "Situação".

## 1. Itens da ata × testes

| Item da ata | Onde está coberto | Situação |
| --- | --- | --- |
| Manter todos os testes existentes | suíte completa | Atendido (487 passando no fim do Bloco 6) |
| Testes para novos indicadores | `test_indicators_extra.py`, `test_indicators_validation.py`, `test_features.py` | Atendido |
| Textos e componentes críticos | `test_disclaimers.py`, `test_ui_components.py`, `test_periods_glossary.py` | Atendido |
| Catálogo de ativos | `test_assets.py`, `test_catalog_doc.py`, `test_catalog_notice.py` | Atendido |
| Logos e fallbacks | `test_asset_logos.py` | Atendido |
| Dados insuficientes | `test_data_availability.py`, `test_comparison_checks.py` | Atendido |
| Ativos sem histórico completo / períodos diferentes | `test_data_availability.py`, `test_comparison_checks.py` | Atendido |
| Cálculos com valores ausentes | `test_indicators_validation.py`, `test_risk_metrics.py`, `test_comparison_edges.py`, `test_review_adjustments.py` | Atendido |
| Filtros sem resultado | `test_assets.py::test_get_assets_with_no_match_returns_empty_list` | Atendido |
| Exportação CSV | `test_exports.py` (função em `core/exports.py`, usada nas 4 páginas com download) | Atendido |
| Validação de datas | `test_date_validation.py` (regra em `core/date_validation.py`, usada na barra lateral); `test_data_loader.py` cobre a normalização da data final | Atendido |
| Cobertura mínima de 80% | 100% | Atendido |
| Cobertura próxima ou acima de 95% | 100% | Atendido |

## 2. Lacunas de cobertura (última execução)

| Módulo | Cobertura | Linhas sem teste | Tratamento |
| --- | ---: | --- | --- |
| `comparison.py` | 100% | — | Fechado por `test_comparison_edges.py` |
| `data_processor.py` | 100% | — | Fechado por `test_data_processor_edges.py` |
| `assets.py` | 100% | — | Fechado por `test_coverage_gaps.py` |
| `data_loader.py` | 100% | — | Fechado por `test_coverage_gaps.py` |
| `indicator_docs.py` | 100% | — | Fechado por `test_coverage_gaps.py` |
| `indicators_extra.py` | 100% | — | Fechado por `test_coverage_gaps.py` |
| `data_availability.py` | 100% | — | Fechado por `test_coverage_gaps.py` |

Novos módulos de 07/10 (`simulation.py`, `risk_metrics.py`, `analyzer.py`, `visualizations.py`) estão em 100%.

## 2.1 Evolução durante o Plano 2

| Bloco | Conteúdo | Testes após o bloco | Instruções em `core/` | Observação |
| --- | --- | ---: | ---: | --- |
| 1 | Retornos sem preenchimento de lacunas; alinhamento por fim de período | 405 | 1081 | Executado pelo autor |
| 2 | Sazonalidade por anos, meses e janela | 425 (previsto) | — | Sem registro da execução isolada |
| 3 | Comparação ampliada (sazonalidade comparada, textos) | 429 | — | Executado pelo autor |
| 4 | Textos da simulação | 435 | 1197 | Executado pelo autor |
| 5 | Roteiros "Como ler este gráfico" | 465 | 1208 | Executado pelo autor |
| 6 | Tendência histórica | 487 | 1251 | Executado pelo autor |

Todos os módulos novos de `core/` (`returns_utils.py`, `seasonality.py`, `trend.py`, `chart_guides.py`, `comparison_texts.py`, `simulation_texts.py`) estão em 100%.

## 2.2 Camada de linguagem (dezembro de 2026)

Da liberação da camada com modelo (01/12/2026) à sazonalidade (02 e 03/12/2026), a suíte passou de 1.520 para 1.664 testes, sempre com `core/` a 100%. O vídeo da página inicial refeito em 03/12/2026 (12 cenas, com a explicação assistida) ganhou 2 testes do roteiro da animação (`tests/test_video_recursos.py`): 1.666. O selo de protótipo ao lado do logo ganhou 1 teste: 1.667. A série completa como período padrão (10/12/2026) ganhou 1: 1.668, com 4.422 instruções em `core/`. A faixa de período no topo das páginas (`core/period_bar.py`, no mesmo dia) ganhou 5: 1.673, com 4.450 instruções. A frequência, que passou para a mesma faixa, ganhou 1: 1.674. A análise refeita ao trocar período ou frequência na faixa ganhou 3: 1.677, dois deles de fumaça que clicam em "Comparar ativos" e "Carregar Dados" com os dados da demonstração; o da comparação cobre o erro que a faixa tinha introduzido no botão (variável `today` apagada) e que nenhum teste pegava. As páginas de um ativo abrindo já carregadas com a análise feita em outra página ganharam 2: 1.679. A Comparação seguindo a última análise (ativo, período e frequência) ganhou 2: 1.681. Nenhum teste chama a API de verdade: `tests/conftest.py` apaga as chaves do ambiente, bloqueia `urllib.request.urlopen` e aponta a lista de acesso para um caminho inexistente.

| Área | Onde está coberto |
| --- | --- |
| Prompts v1.1 e v1.2, hashes aprovados e trava de versão | `test_llm_rodada3.py`, `test_llm_validacao.py`, `test_llm_calibracao.py` |
| Verificação de datas no validador (17 verificações) | `test_llm_exp.py` |
| Conjuntos congelados (fase2-v1, fase3-v1) e respostas do template | `test_llm_conjunto_fase3.py`, `test_llm_rodada3.py` |
| Planilhas cegas, análise e terceira avaliadora (r2, r3 e sazonalidade) | `test_llm_planilhas_validacao.py`, `test_llm_analise_validacao.py`, `test_llm_sazonalidade_tela.py` |
| Modo experimental, acesso nominal e limites por sessão e por dia | `test_experimental_mode.py`, `test_llm_template_tela.py` |
| Ícones e caixa da explicação (formato da tela, origem, contagens inteiras) | `test_llm_template_tela.py`, `test_llm_sazonalidade_tela.py` |
| Contextos da sazonalidade (regra dos 8 anos, iguais aos casos validados) | `test_llm_sazonalidade_tela.py` |

## 3. Limitações conhecidas desta medição

- A cobertura mede apenas `core/`. Páginas (`app/views/`) e componentes
  (`app/ui/`) não entram na porcentagem; sua verificação visual é manual
  (`docs/roteiro_conferencia_navegador.md`). Testes estruturais leem o código
  das páginas e de `app/ui/` (roteiro por gráfico, linguagem neutra, texto
  obrigatório da simulação), mas não renderizam a interface.
- Testes que dependem de rede (yfinance) usam objetos simulados e não
  garantem a disponibilidade real do Yahoo Finance.
- Cobertura alta não prova que a regra de negócio esteja correta; os
  valores esperados dos testes foram calculados à mão.
- **Critério para o congelamento:** a suíte padrão (`python -m pytest`, sem `-W error`) passa sem falhas e,
  desde 29/11/2026, sem nenhum aviso (decisão do orientador, 29/11/2026).
- **Limitação conhecida com `-W error`:** 7 testes de `tests/test_llm_experiment.py` falham no modo estrito,
  porque o código de `experiments/llm_7a` abre planilhas CSV e não as fecha (`ResourceWarning`). A área é
  protegida por hash: corrigir exigiria mudar os arquivos e uma nova ratificação, por um aviso que só aparece
  nesse modo. Fica registrada como limitação; a correção só entra se houver revisão da `llm_7a`, com novo hash
  e ratificação. Os testes afetados: `test_sheets_and_analysis_end_to_end`, `test_analyze_validations_and_cli`,
  `test_second_round_excludes_rated_items_and_is_all_calibration`, `test_expected_view_for_refusals_and_third_round_alias`,
  `test_report_has_complementary_agreement_and_distribution`, `test_verificar_rodada_detects_problems_and_passes_clean_sheets`
  e `test_exclude_sheets_removes_identical_responses`.

## 4. Checklist por fase

Antes de cada commit:

```text
[ ] python -m pytest sem falhas
[ ] cobertura total >= 95%
[ ] novos módulos de core/ com testes
[ ] textos de interface sem linguagem de recomendação
[ ] este checkpoint atualizado
```