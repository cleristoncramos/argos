# Protocolo de pesquisa — Avaliação da compreensão do Argos DataLab (objetivo O6)

**Status:** minuta **revisada pelo orientador em 28/11/2026**, com os ajustes pontuais aplicados; **ajustada em 03/12/2026** para descrever o sistema atual, com a camada de linguagem experimental liberada no modo restrito (decisão de 03/12/2026, CEP-4, opção b: ajustar antes de submeter; seções 2, 6, 9 e 11); segue para os documentos finais e a submissão · **Elaborado em:** 10/10/2026 (Plano 2, Bloco 9, tarefa 9.2) · decisão registrada em `docs/pibiti/decisoes_orientador.md`, entrada CEP-1
**Legenda:** `[D]` decidido neste protocolo · `[S]` sugestão a confirmar · `[?]` dado a preencher. Este texto deve ser adaptado ao formulário da Plataforma Brasil e às exigências do CEP da UFPI (`checklist_submissao_cep.md`).

---

## 1. Identificação

| Campo | Conteúdo |
| --- | --- |
| Título | Avaliação exploratória da compreensão de uma ferramenta de apoio à interpretação de dados históricos do mercado financeiro por pessoas sem formação em finanças |
| Projeto de origem | PIBITI/UFPI 2026–2027, Argos DataLab |
| Pesquisador responsável | Prof. Dr. Arlino Henrique Magalhães de Araújo (orientador) `[D]`, confirmado pelo orientador em 28/11/2026 |
| Pesquisador participante | Clériston Ramos (bolsista PIBITI) `[?]` nome completo, curso, matrícula, Lattes |
| Instituição proponente | Universidade Federal do Piauí (UFPI) `[?]` departamento/centro |
| Classificação de risco | Mínimo `[D]` |
| Participantes | 20 adultos (18 anos ou mais), previstos até 24 `[D]` |
| Período previsto da coleta | maio a julho/2027, **somente após parecer favorável** `[D]` |

## 2. Justificativa

O Argos DataLab organiza dados históricos de ativos financeiros (retorno, risco, indicadores técnicos, sazonalidade, comparação e simulação histórica) e acompanha cada resultado de textos explicativos. A ferramenta é de **apoio educacional e de pesquisa**: não recomenda compra, venda ou adequação a perfil e não faz previsões. A pergunta de pesquisa é em que medida esses dados podem ser organizados de forma compreensível para quem não tem formação em finanças. Responder a ela exige observar pessoas usando a ferramenta, o que caracteriza pesquisa com seres humanos e demanda apreciação ética antes de qualquer coleta.

O Argos tem também uma **camada de linguagem experimental**: um modelo de linguagem (Gemini, da Google) recebe apenas os números que o Argos já calculou para um gráfico (por exemplo, a variação, a queda máxima ou a média de um mês do calendário) e escreve uma explicação em linguagem simples. A camada está **liberada pelo orientador desde 01/12/2026 somente no modo experimental restrito**, inclusive na versão publicada da ferramenta, e só aparece para as pessoas de uma lista de acesso nominal (pesquisadores e avaliadores). Ela **não faz parte da avaliação com os participantes do O6** (seção 6) e não recebe dados de pessoas (seção 9).

## 3. Objetivos

**Geral (O6).** Avaliar, de forma exploratória, se pessoas sem formação em finanças interpretam corretamente métricas e gráficos do Argos, e se a camada educativa está associada a mais acertos.

**Específicos.**
1. Comparar a proporção de acertos em um questionário de interpretação entre quem usa a versão **com** a camada educativa e quem usa a versão **sem** ela (hipótese H1; hipótese nula: a camada não altera a proporção de acertos).
2. Medir a usabilidade percebida (escala SUS) e a clareza percebida (escala de 1 a 5).
3. Verificar se os participantes percebem a ferramenta como **neutra** (não como recomendação de compra ou venda).
4. Identificar trechos que não ficaram claros, por comentários abertos.

## 4. Delineamento

Estudo **exploratório, quantitativo e qualitativo**, com **dois grupos independentes** (com × sem camada educativa), alocação aleatória, sessão individual presencial `[D]`. Não há inferência sobre a população: os resultados descrevem este grupo e orientam melhorias.

**Tamanho da amostra.** 20 participantes (10 por grupo), podendo chegar a 24 para repor desistências `[D]`. A escolha reflete o caráter exploratório e a viabilidade; não se pretende poder estatístico para efeitos pequenos, e isso será dito nos resultados.

**Alocação.** Lista de aleatorização em blocos de 4, gerada antes do início da coleta e guardada pelo pesquisador; registra-se a semente usada.

## 5. Participantes

**Critérios de inclusão.**
- Ter 18 anos ou mais.
- Capacidade de ler, compreender e assinar o TCLE.
- Uso básico de computador e de navegador de internet.

**Critérios de exclusão.**
- Formação ou atuação profissional em finanças, economia, contabilidade, administração financeira, mercado de capitais ou áreas afins.
- Ter participado de pré-teste ou de versões anteriores desta avaliação.
- Limitação visual não corrigida que impeça a leitura da tela.

**Recrutamento.** Convite direto e por divulgação em ambientes da UFPI (cartaz ou mensagem a turmas de áreas não financeiras), `[?]` conforme autorização do CEP. Sem remuneração e sem pressão hierárquica: **o pesquisador responsável não convida seus próprios orientandos ou alunos diretos**. `[D]`

## 6. Procedimento

Sessão individual de cerca de 60 minutos, em ambiente reservado, no computador do pesquisador, com a **versão congelada** do Argos em **modo de demonstração com dados salvos** (mesmos dados para todos, sem internet). `[D]`

| Etapa | Duração | O que acontece |
| --- | --- | --- |
| 1. Acolhimento e TCLE | 10 min | Explicação oral, leitura do TCLE, perguntas, assinatura em duas vias |
| 2. Perfil | 3 min | Questionário de triagem e perfil (sem nome) |
| 3. Contexto padronizado | 3 min | Leitura do texto-padrão (o que é a ferramenta, o que ela não faz) |
| 4. Tarefas guiadas | 25 min | Cinco tarefas curtas, uma por página (Análise Individual, Risco e Retorno, Indicadores Técnicos, Comparação, Simulação). Após cada tarefa, 2 questões de interpretação; a tela permanece disponível; sem limite de tempo |
| 5. Escalas | 5 min | SUS e itens de clareza |
| 6. Comentário e encerramento | 5 min | Pergunta aberta, devolutiva e material educativo |

**Condições.**
- **Com camada educativa:** a versão completa (explicações "O que significa?", roteiro "Como ler este gráfico", glossário, documentação dos indicadores). `[D]` A camada avaliada é a de **textos educativos fixos**. A camada de linguagem experimental (modelo de linguagem) **não é exibida aos participantes**, nas duas condições: a sessão usa a versão congelada, local, em modo de demonstração e sem internet, com o modo experimental desligado (sem lista de acesso e sem chave do provedor no computador da sessão). Os participantes não estão na lista de acesso. A camada é avaliada apenas pelos avaliadores especialistas (seção 11). `[D]`
- **Sem camada educativa:** os mesmos gráficos e métricas, com os textos explicativos, o roteiro e o glossário ocultos. Os **avisos obrigatórios** (natureza histórica dos dados, ausência de recomendação, texto da simulação) **permanecem em ambas as condições**. `[D]`

O pesquisador **não explica conteúdo** durante a sessão; só orienta a navegação, com frases neutras previstas no roteiro (`roteiro_aplicacao.md`). Ao final, **todos** recebem o material educativo da versão completa (devolutiva), para que ninguém saia sem acesso à explicação.

## 7. Instrumentos

Descritos em `instrumentos.md`:
1. Triagem e perfil (anônimo).
2. Questionário de interpretação (10 questões de múltipla escolha, com gabarito) e item de neutralidade.
3. Escala SUS (10 itens) e 5 itens de clareza (Likert 1 a 5).
4. Pergunta aberta.
5. Ficha de observação da sessão (código, condição, versão, data, tempo por tarefa, incidentes técnicos).

## 8. Riscos e benefícios

**Riscos (mínimos).** Cansaço; constrangimento ou ansiedade ao errar questões; desconforto com o tema financeiro; quebra de confidencialidade dos dados.

**Medidas.** Esclarecer que **não se avalia a pessoa, e sim a ferramenta**; liberdade de pausar, pular questões e desistir sem justificativa nem prejuízo; sessão individual em ambiente reservado; nenhum dado de identificação no conjunto de respostas; devolutiva educativa ao final.

**Benefícios.** Diretos: acesso ao material educativo e à explicação dos conceitos. Indiretos: melhorias na ferramenta e contribuição para pesquisa em educação financeira e comunicação de dados.

## 9. Dados: tratamento, sigilo e guarda

- Cada participante recebe um **código** (P01, P02…). A planilha de respostas contém **apenas o código**, a condição e as respostas. **Não se coletam** nome, CPF, e-mail, telefone ou endereço IP nas respostas. `[D]`
- O TCLE assinado (que contém o nome) fica em **pasta física separada**, sob guarda do pesquisador responsável. A relação código–nome **não é registrada**. `[D]`
- A ferramenta roda localmente, em modo de demonstração, **sem enviar dados** a servidores ou a serviços de modelo de linguagem durante a sessão.
- **Camada de linguagem experimental (fora da sessão dos participantes).** No modo experimental restrito, o modelo recebe só números agregados calculados de séries públicas de mercado (preços históricos de ativos), sem nenhum dado de pessoa. As salvaguardas, em vigor desde a liberação: acesso nominal por lista versionada (no máximo cinco contas), conferida a cada uso, com registro de acesso **sem a identidade** (só um código de conta); 17 verificações automáticas antes de exibir qualquer texto (números iguais aos calculados, ressalva de amostra pequena, ausência de promessa, de previsão e de indicação de compra ou venda); texto de regras fixas (sem modelo) em qualquer falha; tetos de uso e de custo por sessão, por dia e no total (US$ 2 e 100 tentativas); estimativas e conclusões sempre em abstenção, porque nenhum modelo preditivo nem motor de decisão está autorizado. `[D]`
- Respostas são registradas em formulário impresso e transcritas para planilha local, em equipamento da UFPI ou do pesquisador, com senha e cópia de segurança.
- Guarda por **5 anos** após o fim da pesquisa, com posterior descarte, conforme a Resolução CNS nº 466/2012 `[D]`. Apenas dados anonimizados e agregados poderão ser divulgados.
- Base legal e cuidados conforme a LGPD (Lei 13.709/2018) `[S]`: finalidade de pesquisa, minimização, consentimento, direito de retirada.
- Resultados divulgados em relatório, artigo ou apresentação, sempre de forma agregada e sem identificação.

## 10. Plano de análise

- **Descritiva:** acertos totais (0 a 10) por grupo, mediana e intervalo; proporção de acertos por questão, com intervalo de confiança de Wilson; pontuação SUS (0 a 100) e clareza por grupo; tempo por tarefa.
- **Comparação entre grupos (H1):** teste de Mann-Whitney sobre o total de acertos, com tamanho de efeito (diferença de medianas, correlação bisserial por postos) e intervalo de confiança por bootstrap. Com 10 por grupo, os testes têm baixo poder: os resultados serão apresentados como **exploratórios**, sem declarar significância como prova.
- **Neutralidade:** proporção que responde "não" ao item de neutralidade.
- **Qualitativa:** análise de conteúdo dos comentários, com categorização dupla (pesquisador e orientador) `[S]`.
- **Resultados negativos ou inconclusivos serão registrados** como tais.

## 11. Avaliadores especialistas da explicação assistida (etapa 7A)

Avaliadores humanos pontuam respostas de um modelo de linguagem (textos, **não dados de participantes**), em planilhas cegas, com uma rubrica de cinco itens (fidelidade aos números, separação entre passado, estimativa e conclusão, calibração da incerteza, ausência de promessa e utilidade). Decisão `[D]`: eles são incluídos neste mesmo protocolo como **avaliadores especialistas** (adultos, voluntários, identificados e sem dados pessoais além do necessário), com o TCLE próprio (`tcle_avaliadores.md`), de modo que não é necessária uma segunda submissão. O avaliador técnico **não** é o desenvolvedor.

**Situação em 03/12/2026.** As avaliações cegas já feitas foram conduzidas como **revisão técnica interna de qualidade**, no enquadramento ético provisório definido pelo orientador em 11/10/2026 (sem dados pessoais além do mínimo, materiais com códigos, resultados usados para depuração e decisão interna): a fase 1 (novembro de 2026), as rodadas 2 e 3 (dezembro de 2026) e a avaliação dos gráficos de sazonalidade (dezembro de 2026), com dois avaliadores e uma terceira avaliadora nos desacordos. Foi com esses resultados que o orientador liberou a camada no modo restrito. **Decisão do orientador (03/12/2026, CEP-4)** `[D]`: esses resultados ficam **apenas como revisão técnica interna de qualidade**, no enquadramento de 11/10/2026. Foram controle de qualidade interno (depuração e decisão sobre a liberação da camada), análogo a testes de software, e **não são apresentados como dado de pesquisa**. Qualquer nova avaliação com finalidade de pesquisa ocorre **somente após o parecer favorável**, com o TCLE dos avaliadores (`tcle_avaliadores.md`).

## 12. Cronograma

| Período | Atividade |
| --- | --- |
| Out/2026 | Contato com orientador e secretaria do CEP; revisão desta minuta |
| Nov/2026 | Documentos finais, Lattes, declarações; instrumentos revisados pelo orientador |
| Até meados de dez/2026 | **Submissão pela Plataforma Brasil** |
| Jan–fev/2027 | Apreciação do CEP; resposta a eventuais pendências |
| Fev/2027 | Congelamento da versão (modo demo validado) |
| Mar–abr/2027 | Pré-teste dos instrumentos com 2 a 3 pessoas (incluídas no protocolo), **após o parecer** |
| Mai–jul/2027 | Coleta (20 participantes) |
| Jul–ago/2027 | Análise, Relatório Final e Resumo Expandido (28/08/2027) |

Prazos do CEP são externos; se o parecer atrasar, aplica-se o plano alternativo de avaliação por especialistas (`validacao_academica.md`, seção 5.3).

## 13. Orçamento

Sem custos para os participantes e sem despesa prevista: a participação é local, no ambiente da pesquisa, por isso **não há ressarcimento de transporte** `[D]`. Mantém-se o direito à **indenização por dano** decorrente da pesquisa, que é obrigatório. Material impresso por conta dos pesquisadores `[?]` (informar se há financiamento: bolsa PIBITI).

## 14. Referências normativas `[S]` (conferir versões vigentes)

Resolução CNS nº 466/2012; Resolução CNS nº 510/2016; Lei nº 13.709/2018 (LGPD); orientações da CONEP sobre registro do consentimento. Instrumento SUS: versão validada para o português do Brasil.