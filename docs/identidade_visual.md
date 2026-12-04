# Identidade visual do Argos

**Marca:** Argo Navis · **Escolhida em:** 28/11/2026, entre seis propostas de logomarca · **Código:** [`app/ui/brand.py`](../app/ui/brand.py) · **Arquivos:** [`app/assets/marca/`](../app/assets/marca/)

<p align="center"><img src="../app/assets/marca/argos-logotipo.svg" alt="Logotipo do Argos" width="520"></p>

## 1. Conceito

Argo Navis era a grande constelação do navio Argo, usada pelos navegadores antigos para se orientar. O símbolo forma a letra **A** com estrelas ligadas por traços finos:

- a **estrela do topo** é a estrela-guia;
- a **travessa do A** se estende como a linha do horizonte;
- as **estrelas da base e da travessa** lembram uma rede de pontos de dados.

Como os navegadores com as estrelas, a plataforma se orienta por pontos de referência: os dados históricos. A marca liga o nome Argos, o navio Argo e a viagem dos argonautas ao tema de dados, sem prometer resultado nem sugerir previsão.

## 2. Símbolo em três níveis de detalhe

Traços finos somem em tamanhos pequenos. Por isso o símbolo tem três versões, todas geradas por `symbol_svg(size, detail=...)` em `app/ui/brand.py`:

| Nível (`detail`) | Traço | Elementos | Quando usar |
| --- | --- | --- | --- |
| `full` | fino (2,2) | estrela-guia, duas estrelas na base, duas na travessa e duas soltas | a partir de ~120 px: cartão "O símbolo" do Sobre o Projeto, capas e materiais impressos |
| `medium` | médio (4) | estrela-guia e as duas estrelas da base | de ~40 a ~100 px: título da página inicial, topo do Sobre o Projeto e logotipo horizontal |
| `icon` | reforçado (11) | só a estrela-guia | até ~40 px: aba do navegador, barra lateral, barra superior da página inicial e modal acadêmico |

## 3. Variantes de cor

| Variante (`variant`) | Traços | Estrela-guia e base | Uso |
| --- | --- | --- | --- |
| `light` (padrão) | tinta `#111111` | carmim `#C8102E` | fundos claros (papel e branco) |
| `dark` | papel `#F7F6F2` | rubi `#E11D48` | fundos escuros |
| `mono` | tinta `#111111` | tinta `#111111` | impressão em uma cor, carimbos e documentos em preto e branco |

## 4. Paleta

A marca usa a mesma paleta do tema do sistema (`.streamlit/config.toml`); um teste confere que as duas continuam iguais.

| Cor | Hex | Papel |
| --- | --- | --- |
| Carmim | `#C8102E` | cor principal: estrela-guia, botões e destaques |
| Carmim escuro | `#B50E29` | linha da plataforma no logotipo, links |
| Rubi | `#E11D48` | estrelas secundárias; estrela-guia em fundo escuro |
| Laranja | `#F97316` | estrela solta; fim do degradê do título da página inicial |
| Tinta | `#111111` | traços do símbolo e texto |
| Grafite | `#2A2A2A` | linhas finas e bordas |
| Papel | `#F7F6F2` | fundo das páginas |
| Papel 2 | `#EFEDE7` | fundo secundário |

O degradê carmim → rubi → laranja (`#B50E29 → #E11D48 → #F97316`) continua como acento, por exemplo nos números da página inicial; o símbolo em si não usa degradê.

## 5. Tipografia

- **Texto da interface:** Source Sans, a fonte padrão do Streamlit.
- **Logotipo:** "ARGOS" em caixa alta, peso 800, com espaçamento largo; a linha "Plataforma de Análise Histórica de Ativos Financeiros" em carmim escuro, peso 600.
- **Gráficos (Plotly):** Inter, com Arial como alternativa.

## 6. Arquivos da marca

Todos em `app/assets/marca/`, gerados por `python scripts/gerar_marca.py` a partir de `app/ui/brand.py`. Não edite os arquivos à mão: mude o desenho em `brand.py` e rode o script; o teste `tests/test_brand.py` falha se os arquivos ficarem diferentes do gerador.

| Arquivo | Conteúdo | Onde aparece |
| --- | --- | --- |
| `argos-navis.svg` | símbolo completo, fundo claro | README, documentos |
| `argos-navis-escuro.svg` | símbolo completo, fundo escuro | apresentações e materiais em fundo escuro |
| `argos-navis-monocromatico.svg` | símbolo em uma cor | impressão em preto e branco |
| `argos-navis-icone.svg` | símbolo de traço reforçado | barra lateral recolhida |
| `argos-logotipo.svg` | símbolo, ARGOS e a linha da plataforma | README, capas |
| `argos-logotipo-escuro.svg` | o mesmo, para fundo escuro | apresentações |
| `argos-logotipo-barra.svg` | símbolo e ARGOS, sem a linha da plataforma | topo da barra lateral (`st.logo`) |
| `argos-favicon.png` | ícone de 64 px, fundo transparente | aba do navegador, em todas as páginas |

## 7. Onde a marca aparece no sistema

- **Aba do navegador:** `argos-favicon.png` em todas as páginas (`page_icon()` em `brand.py`), no lugar dos emojis de cada página.
- **Barra lateral:** logotipo no topo, em todas as páginas de análise; com a barra recolhida, fica só o símbolo.
- **Página inicial:** símbolo na barra superior e ao lado do título "Argos".
- **Modal Informações acadêmicas:** símbolo ao lado do nome do sistema.
- **Sobre o Projeto:** símbolo no topo e o cartão "O símbolo: Argo Navis" na seção "Por que Argos".
- **Vídeo da página inicial:** símbolo na barra superior e na abertura.

## 8. Cuidados de uso

- Manter a estrela-guia em destaque: sem ela, o símbolo pode ser lido como uma letra A genérica.
- Não distorcer, girar nem trocar as cores fora das variantes acima.
- Deixar uma margem livre ao redor do símbolo de pelo menos a altura da estrela-guia.
- Em tamanhos até ~40 px, usar sempre a versão `icon`.
- O **vídeo "Tour pelos recursos"** da página inicial (regravado em 28/11/2026 e refeito em 03/12/2026) usa a marca na barra superior e abre com o símbolo se desenhando como uma constelação. A versão de 03/12/2026 tem 12 cenas (cerca de 85 s), transições com desfoque suave e uma cena da explicação assistida em que o símbolo Argo Navis gira enquanto o texto é gerado, como no sistema. A animação fica em `scripts/video_recursos/animacao.html`; ao mudar a marca, ajuste-a e regrave com `scripts/gravar_video_recursos.py`.
