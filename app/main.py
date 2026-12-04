import os
import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

# Permite importar app/ e core/ ao executar `streamlit run app/main.py`
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.reload_guard import reload_if_changed

# O Streamlit só recarrega módulos da pasta app/; depois de um deploy, os de
# core/ continuariam na versão antiga. Se o código mudou, recarrega todos.
reload_if_changed(Path(PROJECT_ROOT))

from app.ui.brand import ICON_PATH, LOGO_PATH, page_icon
from app.ui.demo_banner import render_demo_banner
from app.ui.design import apply_global_style
from app.ui.memory_monitor import render_memory_monitor
from app.ui.pages import FOOTER_PAGES, HOME_PAGE, MENU_PAGES
from app.ui.prototype_badge import render_prototype_badge
from app.ui.sidebar_footer import render_sidebar_footer

# ==========================================================
# 0. Bloqueio do tradutor via injeção JS no documento pai
# ==========================================================
def bloquear_tradutor_nativo():
    """
    Injeta as tags anti-tradução via JavaScript, atuando diretamente
    no documento do navegador (não no arquivo estático do pacote).
    Funciona em qualquer ambiente de deploy, inclusive com FS somente-leitura.
    """
    components.html(
        """
        <script>
        (function() {
            try {
                var doc = window.parent.document;

                // 1. Ajusta o idioma e o atributo translate na tag <html>
                doc.documentElement.setAttribute('lang', 'pt-BR');
                doc.documentElement.setAttribute('translate', 'no');

                // 2. Injeta a meta tag oficial do Google, se ainda não existir
                if (!doc.querySelector('meta[name="google"]')) {
                    var meta = doc.createElement('meta');
                    meta.name = 'google';
                    meta.content = 'notranslate';
                    doc.head.appendChild(meta);
                }

                // 3. Marca o body como notranslate também (reforço)
                doc.body.classList.add('notranslate');
            } catch (e) {
                // Ignora silenciosamente caso algo bloqueie o acesso ao parent
            }
        })();
        </script>
        """,
        height=0,
        width=0,
    )

# Executa a função imediatamente ao carregar o main.py
bloquear_tradutor_nativo()


# ==========================================================
# 1. Configuração da Página
# ==========================================================
st.set_page_config(
    page_title="Argos",
    page_icon=page_icon(),
    layout="wide",
    initial_sidebar_state="expanded",
)


# Marca Argo Navis no topo da barra lateral; recolhida, fica só o símbolo.
st.logo(str(LOGO_PATH), size="large", icon_image=str(ICON_PATH))


# ==========================================================
# 2. Definição Explícita das Páginas
# ==========================================================
# A ordem vem de app/ui/pages.py, a mesma dos "Primeiros passos" da home:
# análises primeiro, "Sobre o Projeto" por último.
home_page = st.Page(HOME_PAGE.path, title=HOME_PAGE.title, icon=HOME_PAGE.icon, default=True)
menu_pages = [st.Page(spec.path, title=spec.title, icon=spec.icon) for spec in MENU_PAGES]
# Configurações e "Sobre o Projeto" continuam registradas na navegação (os links do rodapé trocam de página
# sem recarregar e sem perder os parâmetros), mas o CSS do rodapé as tira da lista do menu.
footer_pages = [st.Page(spec.path, title=spec.title, icon=spec.icon) for spec in FOOTER_PAGES]


# ==========================================================
# 3. Configuração do Menu de Navegação Nativo
# ==========================================================
pg = st.navigation({
    "Menu Principal": [home_page, *menu_pages, *footer_pages]
})

# Rodapé fixo da barra lateral com Configurações e "Sobre o Projeto" (pedido do autor, 03/12/2026).
render_sidebar_footer(footer_pages)


# ==========================================================
# 4. Injeção Dinâmica de CSS e do Ícone "Home" (Casinha)
# ==========================================================
apply_global_style()

if pg != home_page:
    # A casinha fica DENTRO da barra lateral e rola junto com o menu (correção de 03/12/2026: com
    # position:fixed ela ficava parada na tela e cobria os itens do menu ao rolar).
    st.sidebar.markdown("""
        <style>
        /* Oculta rigorosamente a primeira opção ("Início") do menu nativo */
        [data-testid="stSidebarNav"] ul li:first-of-type {
            display: none !important;
        }
        
        /* Empurra o menu "Menu Principal" para baixo, abrindo espaço
           para a casinha ficar posicionada acima dele */
        [data-testid="stSidebarNav"] {
            margin-top: 60px !important;
        }
        
        /* POSITION ABSOLUTE em relação à área que rola da barra lateral
           (stSidebarContent): abaixo do botão de recolher/expandir,
           alinhada à esquerda, acima do "Menu Principal", e rolando
           junto com ele. O contêiner do Streamlit em volta do link
           perde o position:relative e não ocupa espaço. */
        [data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.fixed-home-btn) {
            position: static !important;
            margin-bottom: -1rem !important;
        }

        .fixed-home-btn {
            position: absolute !important;
            top: 55px !important;
            left: 25px !important;
            font-size: 1.5rem !important;
            text-decoration: none !important;
            z-index: 999999 !important;
            opacity: 0.5;
            transition: opacity 0.2s ease, transform 0.2s ease !important;
        }
        
        .fixed-home-btn:hover {
            opacity: 1;
            transform: scale(1.1) !important;
        }
        </style>
        
        <!-- Link HTML puro da Casinha -->
        <a href="/" target="_self" class="fixed-home-btn" title="Ir para a Home">🏠</a>
    """, unsafe_allow_html=True)


# ==========================================================
# 5. Aviso do modo de demonstração (versão congelada, dados salvos)
# ==========================================================
render_demo_banner()

# Selo de protótipo evolutivo na barra lateral, em todas as páginas.
render_prototype_badge()

# Monitor de RAM (limite do Streamlit Cloud). Fica antes de pg.run() porque as
# páginas podem interromper a execução com st.stop(); fica fixo no canto inferior esquerdo.
render_memory_monitor()


# ==========================================================
# 6. Executa a Página Selecionada
# ==========================================================
pg.run()

