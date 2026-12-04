"""
Ordem oficial das páginas do sistema.

O menu principal (`app/main.py`) e os atalhos "Primeiros passos" da página
inicial são montados a partir desta lista, para nunca divergirem. O menu e os
atalhos mostram só os módulos de análise, na ordem do fluxo de estudo. Desde
03/12/2026 (pedido do autor), "Configurações" e "Sobre o Projeto" saíram do menu e
ficam no rodapé fixo da barra lateral (`FOOTER_PAGES`), como nas configurações de
VS Code, Slack e Notion. O botão "Get Started" abre a primeira página.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class PageSpec:
    path: str          # relativo a app/main.py
    title: str
    icon: str
    description: str   # texto do cartão "Primeiros passos" (módulos de análise)


HOME_PAGE = PageSpec("views/home.py", "Início", "🏠", "")

# Módulos de análise (numerados no cabeçalho e com cartão em "Primeiros passos").
ANALYSIS_PAGES = (
    PageSpec("views/analise_individual.py", "Análise Individual", "📈",
             "Preço, volatilidade mensal e sazonalidade de um ativo ao longo do tempo."),
    PageSpec("views/comparacao_ativos.py", "Comparação de Ativos", "⚖️",
             "De 2 a 5 ativos em base 100, correlação e resumo de risco e retorno."),
    PageSpec("views/indicadores_tecnicos.py", "Indicadores Técnicos", "📉",
             "Médias móveis, Bandas de Bollinger, RSI e MACD com guias de leitura."),
    PageSpec("views/risco_retorno.py", "Risco e Retorno", "⚠️",
             "Volatilidade, Sharpe, drawdown máximo e distribuição dos retornos."),
    PageSpec("views/simulacao_aportes.py", "Simulação de Aportes", "🧪",
             "E se eu tivesse investido? Simulação histórica, sem custos nem impostos."),
    PageSpec("views/panorama_catalogo.py", "Panorama do Catálogo", "🗂️",
             "Todos os ativos de um grupo no mesmo período: variação, volatilidade e queda máxima."),
)

# Etapa 4 da DL2: preferências (referência padrão) e catálogo. Não é módulo de análise.
SETTINGS_PAGE = PageSpec("views/configuracoes.py", "Configurações", "⚙️",
                         "Referência de comparação padrão e catálogo de ativos.")
ABOUT_PAGE = PageSpec("views/sobre_projeto.py", "Sobre o Projeto", "📊",
                      "Objetivos, metodologia de cálculo, fontes de dados e limitações.")

# Menu principal: só as análises. Configurações e "Sobre o Projeto" ficam no rodapé da barra lateral.
MENU_PAGES = ANALYSIS_PAGES
FOOTER_PAGES = (SETTINGS_PAGE, ABOUT_PAGE)
# Ícones do rodapé, discretos (Material, monocromáticos), no lugar dos emojis do menu.
FOOTER_ICONS = {SETTINGS_PAGE.path: ":material/settings:", ABOUT_PAGE.path: ":material/info:"}

# Destino do botão "Get Started": a primeira página do menu.
START_PAGE = MENU_PAGES[0]

# Destino do clique numa logomarca do mosaico da página inicial.
INDIVIDUAL_PAGE = ANALYSIS_PAGES[0]
