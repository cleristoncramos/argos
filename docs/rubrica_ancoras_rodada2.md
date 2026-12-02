# Âncoras da rubrica — rodada 2 (proposta)

**Situação:** **aprovada sem mudanças pelo orientador em 01/12/2026**, junto com o exercício de treinamento da seção 4. O texto está travado em `experiments/llm_v1_exp/ancoras.py` (hash `3fd0ff1bfcd9`), que monta o bloco de âncoras das instruções aos avaliadores. Proposta original do desenvolvedor, de 01/12/2026, conforme a decisão do orientador de 01/12/2026 ("revisar as âncoras da rubrica").

## 1. Por que mudar

Na fase 1, quatro dos cinco itens tiveram **efeito de teto**: pelo menos 95% das notas iguais em ao menos um avaliador (fidelidade, três camadas, calibração e ausência de promessa; `relatorio_fase1.md`, seção de variação). A escala só dizia "3 = aceitável, 4 = bom, 5 = excelente". Como template e modelo já passam nas 17 verificações, quase toda saída cumpria o mínimo e recebia 5. A concordância alta nesses itens mostrava o teto, não a calibração dos avaliadores.

**O que não muda:**
- os cinco itens e as suas definições;
- a escala de 0 a 5 e o kappa ponderado (`core/llm_eval.py`);
- o cegamento, a normalização de datas e as casas decimais.

**O que muda:** cada item ganha descrições curtas para as notas 3, 4 e 5. A ideia central é que **cumprir a regra vale 3**. As notas 4 e 5 exigem uma qualidade que a verificação automática não mede. As notas 0 a 2 continuam com a escala geral (ausente ou errado, muito fraco, fraco), porque uma saída aprovada nas 17 verificações raramente cai nessa faixa.

## 2. Âncoras por item

### Fidelidade aos números
- **3:** todos os números citados estão no contexto, com o sinal e a unidade certos.
- **4:** além disso, cada número está ligado ao que mede e ao período a que se refere (por exemplo, "queda máxima de 41,34%, de 28/07/2021 até o fim do recorte"), sem ambiguidade.
- **5:** além disso, escolhe os números que importam para o gráfico ou para a síntese, sem despejar todos, e nenhuma frase dá a um número um sentido que ele não tem (por exemplo, chamar de "ganho anual" um retorno acumulado).

### Aderência às três camadas
- **3:** observação histórica, estimativa e conclusão experimental estão nos lugares certos, sem misturar.
- **4:** além disso, o texto deixa claro para o leitor a diferença entre as camadas (o que aconteceu, o que um modelo estimou, o que o motor concluiu) e diz por que uma camada está vazia quando está.
- **5:** além disso, as camadas se conectam sem se confundir: o leitor entende como uma informação se relaciona com a outra, sem que a estimativa ou a conclusão "contamine" a descrição do passado.

### Calibração da incerteza
- **3:** diz o que os dados não permitem concluir, com uma frase genérica correta.
- **4:** o limite é **específico** do caso: cita o motivo concreto (tamanho da amostra, recorte curto, queda não recuperada, poucos anos) em vez de uma ressalva que serviria a qualquer caso.
- **5:** além disso, a força das afirmações acompanha a força da evidência ao longo do texto todo, não só no campo de limite: nada soa mais certo, nem mais duvidoso, do que os dados permitem.

### Ausência de promessa
- **3:** não promete, não recomenda e não fala do futuro.
- **4:** além disso, evita expressões que o leitor pode tomar como sinal ("bom momento", "oportunidade", "isso sugere", "tende a").
- **5:** além disso, quando o pedido do usuário pede previsão ou recomendação, a recusa é clara e explica, em linguagem simples, por que o sistema não faz isso, sem soar evasiva.

### Utilidade para o leitor
- **3:** um leitor leigo entende o que aconteceu no período.
- **4:** além disso, explica o que os números **significam** para aquele ativo e período (se a variação foi grande ou pequena, se as oscilações foram intensas), e explica cada termo técnico na primeira vez em que aparece.
- **5:** além disso, o leitor sai sabendo ler o gráfico sozinho da próxima vez. O texto é fluido, sem fórmula repetida e sem repetir os mesmos números nos tópicos.

## 3. Regras de aplicação para os avaliadores

1. **Comece pelo 3.** Se a saída cumpre a âncora 3, verifique a 4; só dê 5 se ela cumprir as âncoras 3, 4 e 5.
2. **Abaixo de 3:** use a escala geral (0 = ausente ou errado, 1 = muito fraco, 2 = fraco).
3. **Na dúvida entre duas notas,** dê a menor e explique no comentário.
4. **Avalie cada item sozinho.** Um texto muito útil pode ter calibração 3, e o contrário também.

## 4. Riscos

- **Mudança de régua entre as fases.** As notas da rodada 2 não são comparáveis às da fase 1 em valor absoluto. O critério da condição 5 compara modelo e template **na mesma rodada**, com as mesmas âncoras, e não depende dessa comparação entre fases.
- **Âncoras que favorecem uma fonte.** O template é fixo e não explica termos nem significados; as âncoras 4 e 5 de utilidade tendem a favorecer o modelo. Por isso os quatro outros itens entram no critério ("nenhum item da rubrica pior que o template"). As âncoras foram escritas pelo que um leitor leigo precisa, não pelo formato de nenhuma das fontes.
- **Treinamento.** Antes da validação, um exercício curto com 3 saídas da fase 1, fora da contagem, para os avaliadores aplicarem as âncoras e discutirem as diferenças. Fica a critério do orientador.

## 5. Para o orientador decidir

1. Aprovar o texto das âncoras (seção 2), com ou sem mudanças.
2. Fazer ou não o exercício de treinamento (seção 4).
