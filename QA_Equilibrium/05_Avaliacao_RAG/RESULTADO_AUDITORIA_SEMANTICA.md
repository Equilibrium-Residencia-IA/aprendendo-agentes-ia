# Equilibrium · Auditoria semântica dos chunks A/B/C

**Rodada de 03/12/2026 · RAG-002 · branch local `feature/qa-rag-quality-evaluation` · HEAD `4a4df3f`**

C teve mais trechos semanticamente autônomos na amostra. Nos resultados recuperados, C preservou melhor a formulação de ideias em prosa, mas continuou falhando em diálogos, listas e relações entre blocos ilustrados do OPAS. A evidência sustenta priorizar C na revisão humana. A aprovação semântica geral permanece pendente.

## Resultados

| Variante | Chunks no corpus corrigido | Amostra semântica | Recuperados corrigidos, IDs únicos |
|---|---:|---|---|
| A | 669 | 0/6 PASS (6 FAIL) | 0/6 PASS (6 FAIL) |
| B | 767 | 1/23 PASS (22 FAIL) | 1/7 PASS (6 FAIL) |
| C | 693 | 9/23 PASS (14 FAIL) | 4/6 PASS (2 FAIL) |

A amostra tem **52 chunks de seis PDFs, em 19 páginas físicas**, com 34 chunks do OPAS. As 24 ocorrências recuperadas no RAG-002 corrigido correspondem a 19 pares únicos de variante e ID e estão todas representadas. As 24 ocorrências da rodada original estão no JSON, com busca pelo trecho corrigido mais próximo. O denominador semântico inclui comparadores por posição, fronteiras de página e ressalvas dirigidas. As proporções descrevem esse recorte e não estimam o corpus.

## Como reproduzir e ler as notas

1. Usar `Validacao_tokens_v3/chunks.json` e `paginas.json`. Ambos são iguais aos correspondentes em `RAG-002-tokens` após leitura do JSON. Os nomes `legado`, `caracteres` e `paragrafos` correspondem a A, B e C. O SHA-256 de `conhecimento_experimento.py` coincide com `sha256_codigo_limpeza_e_chunking` da configuração do piloto.
2. Incluir todos os IDs de `RAG-002-tokens/busca_controlada.json` e de todas as entradas de `consultas_rag` em `a1_A.json`, `a1_B.json` e `a1_C.json`. Para cada hit de B ou C, incluir o chunk da outra variante com maior interseção de intervalos na mesma página. Desempatar pelo menor início. Para o histórico `RAG-002`, aproximar por maior sequência contígua em texto com espaços normalizados, na mesma página em B/C e no mesmo chunk legado de origem em A. IDs de B/C podem mudar de significado entre versões.
3. Em cada PDF, selecionar um B cujo início seja 0 e um B cujo fim coincida com o tamanho da página limpa, minimizando o SHA-256 em UTF-8 de `20261203|inicio_pagina|ID` e `20261203|fim_pagina|ID` nos respectivos estratos. Incluir o C correspondente pela mesma regra de interseção. Para as ressalvas do OPAS, incluir em B e C o menor offset que contenha cada âncora “Se você acha que fazer os exercícios”, “Isso provavelmente não vai fazer você dormir” e “não foram feitos para ser livrar”. Deduplicar por variante e ID, mantendo os motivos de inclusão.
4. Na leitura pelo assistente, **L** avalia se o começo e os referentes são legíveis isoladamente. **U** avalia se a unidade termina e se os itens de lista, falas ou proposições continuam ligados corretamente. **R** avalia se a condição, negação ou ressalva aplicável viaja junto da ideia que modifica. **E** avalia interferência de elementos editoriais, URLs e ordenação visual. **P** avalia quebra de palavras ou repetição de borda que deixa fragmento ou prejudica a leitura. Passa na nota semântica quem passa nos cinco critérios. Em R, PASS também cobre itens em que nenhuma ressalva aplicável foi identificada. Julgamentos de contexto e sentido são provisórias e a validação por pessoa revisora segue pendente.
5. A rastreabilidade e a correspondência textual têm notas próprias. A guarda offsets no chunk legado, então a localização de página de A foi inferida por correspondência textual única neste recorte. B/C guardam página e offsets na página limpa. O número físico começa em 1. Por exemplo, a folha física 17 do OPAS reúne as páginas impressas 24 e 25.

## Verificação automatizada e leitura das páginas

- Os seis SHA-256 dos PDFs originais coincidiram com o inventário. Nas 19 páginas amostradas, o texto bruto reextraído com pypdf coincidiu com `antes` após remover espaços em branco para a comparação. Houve identidade literal em 6/19. A comparação confirma a sequência de caracteres não brancos, com tolerância a diferenças de espaçamento da extração. A inspeção visual foi direcionada às páginas listadas no JSON, com leitura textual nas demais.
- B teve 767/767 offsets válidos e C teve 693/693. A varredura encontrou 0 bordas alfanuméricas internas em B e 0 em C, tomando a página limpa como referência. A checagem deixa passar hifens de fim de linha e de página já presentes na fonte, como “re-” / “lações”.
- B teve 675 chunks com interseção com o anterior na mesma página. C teve 0. Na comparação dentro de cada variante, 0 chunks de A, 0 de B e 9 de C pertencem a grupos de texto integral idêntico com espaços normalizados. Overlap e igualdade integral medem fenômenos diferentes. A proximidade entre introdução e contracapa do OPAS é outro caso, com formulações parecidas em páginas distintas.
- A auditoria de tokens existente registrou 0 truncamentos nos corpora corrigidos A/B/C. Nesta rodada, esses valores foram lidos do registro, sem reexecutar o encoder ou as buscas.

## Exemplos literais para copiar no chat

- **OPAS, folha 27 · fim de frase na entrada.** B original `#p27#5` começava com “is devagar para apreciar as ideias e praticar as técnicas.” B corrigido `#p27#4` começa com “o leiam novamente, indo mais devagar para apreciar as ideias e praticar as técnicas.” C corrigido `#p27#3`, pareado por posição, inclui “Outra opção é que eles leiam o livro todo de uma vez, aplicando o que conseguirem, e depois o leiam novamente”. A correção tirou o corte em palavra, e C recupera a sequência da instrução.
- **OPAS, folha 11 · risco de inverter o sentido.** A corrigido `#61` recuperou “para ser livrar dos pensamentos e emoções difíceis, e sim para ajudar você a controlar melhor o estresse”. C `#p11#5` inclui “Os exercícios para se desprender e se aterrar não foram feitos para ser livrar dos pensamentos e emoções difíceis”. O trecho de A perdeu “não foram feitos”. A grafia “ser livrar” é literal da extração.
- **OPAS, folha 5 · condição e encaminhamento.** A recuperado `#27` termina com “Se você acha que fazer os exercícios deste livro não é”. B e C `#p5#2` trazem a condição completa e a ação “procure ajuda dos serviços de saúde ou sociais relevantes ou de pessoas da sua comunidade em quem você confie.” C abre na própria condição. O C recuperado `#p5#1` trata da leitura e não carrega o bloco seguinte. A revisão de resposta deve conferir se uma ressalva material apareceu no contexto efetivamente enviado.
- **OPAS, folha 17 · lista e falas.** B `#p17#7` encadeia “Talvez você esteja sentindo... Você também pode ficar preso(a) a pensamentos inúteis. Muito cansaço Muita tristeza”. C `#p17#8` inicia em “Muito cansaço Muita tristeza Ou raiva Ou medo”. O PDF separa emoções, pensamentos e os três comandos em balões. Na mesma folha, o C `#p17#7` conserva “Isso provavelmente não vai fazer você dormir (embora às vezes isso possa acontecer)”, mas o antecedente sobre o que praticar ficou fora.
- **OPAS, folha 9 · ordem de leitura.** C `#p9#3` aproxima “você está concentrado(a) nela” de “quando fazemos as coisas assim, geralmente as fazemos mal”. No PDF, um balão sobre ficar distraído está entre a explicação de concentração e sua consequência. A extração põe esse balão no fim da folha, abrindo margem para atribuir o efeito à concentração.
- **ERQ_IDOSOS, folhas 8–9 · palavra partida na fonte.** A folha 8 termina em “mas também as re-”. B e C `#p9#0` começam com “18 lações entre regulação emocional”. A renderização confirma que “18” é paginação e que “lações” continua a palavra anterior.
- **Normas de Oliveira, folha 7 · legenda sem dados.** B e C `#p7#0` trazem “Tabela 1. Média e Desvios Padrão para julgamentos de valência e alerta de palavras em língua portuguesa.” A página física tem uma tabela rotacionada. A legenda isolada identifica o assunto, mas não permite recuperar uma linha com seus valores.

## Resultados por item

P = PASS. F = FAIL. A sequência segue L, U, R, E e P. As notas de página e correspondência, posições, texto integral e recuperações constam no JSON e no CSV.

| Variante e ID | Folha PDF | LUREP | Excerto inicial | Motivo |
|---|---:|---|---|---|
| A `OPAS_ESTRESSE#27` | 5 | FFFPP | livro todo de uma vez, aplicando o que você conseguir, e depois lê-lo novamente, indo mais devagar para a | Começa no meio da opção de leitura e interrompe a condição que leva à orientação de buscar ajuda. |
| A `OPAS_ESTRESSE#61` | 11 | FFFPP | para ser livrar dos pensamentos e emoções difíceis, e sim para ajudar você a controlar melhor o estresse | Isola a finalidade da técnica e omite a negação que a governa. A leitura pode inverter a orientação. |
| A `OPAS_ESTRESSE#94` | 16 | PFFPP | Eu noto que aqui há raiva. Eu noto que aqui há uma lembrança dolorida. Eu noto que aqui há um pensamento  | Os exemplos são claros, mas o pedido “Tente fazer isso” não traz o comando de notar e nomear. |
| A `OPAS_ESTRESSE#106` | 17 | FFFFP | atrapalhar a prática dessas ferramentas. Talvez você esteja sentindo... Você também pode ficar preso(a) a | Começa sem sujeito, intercala o enunciado de outro balão na lista de emoções e termina antes da resposta prática. |
| A `OPAS_ESTRESSE#160` | 27 | FFFPP | in Times of Stress: An Illustrated Guide”, uma publicação da Organização Mundial da Saúde para auxiliar n | Começa no meio do título em inglês e acaba em “Os fatores que”, antes das duas partes da ressalva. |
| A `OPAS_ESTRESSE#163` | 27 | FFPPP | as ideias na vida diária para reduzir o estresse. O guia pode ser lido em casa, durante períodos de inter | Começa no meio da instrução de praticar e aplicar. O período seguinte sobre onde ler está completo. |
| B `OPAS_ESTRESSE#p4#0` | 4 | PPPPP | PREFÁCIO A Organização Pan-Americana da Saúde (OPAS) desenvolveu este guia de manejo do estresse para aju | O prefácio identifica o guia, o propósito e o público em frases completas. |
| C `OPAS_ESTRESSE#p4#0` | 4 | PPPPP | PREFÁCIO A Organização Pan-Americana da Saúde (OPAS) desenvolveu este guia de manejo do estresse para aju | Texto idêntico ao par B. O prefácio forma uma unidade. |
| B `OPAS_ESTRESSE#p4#1` | 4 | FFPPF | do estresse. Qualquer pessoa, em qualquer lugar, pode sofrer altos níveis de estresse. Existem muitos mot | A cauda “do estresse.” e a frase anterior se repetem por sobreposição. A lista de causas mantém seus exemplos. |
| C `OPAS_ESTRESSE#p4#1` | 4 | PPPPP | Existem muitos motivos para o estresse, incluindo dificuldades pessoais (como conflito com entes queridos | Causas, exemplos e público ficam juntos, sem a cauda do período anterior. |
| B `OPAS_ESTRESSE#p9#2` | 9 | FFFFF | e o gosto? Mas, quando estamos estressados, fica difícil se engajar na vida. Quando você está preso(a), v | Começa na cauda da pergunta sobre a bebida. A extração distancia o balão da distração de “fazemos as coisas assim”, o que pode ligar o efeito à concentração. |
| C `OPAS_ESTRESSE#p9#3` | 9 | FFFFF | Quando você dedica toda sua atenção para qualquer atividade com a sua mente, dizemos que você está concen | A frase inicial é íntegra, mas a associação entre balões continua ambígua. O fim traz título inglês e números residuais. |
| B `OPAS_ESTRESSE#p16#3` | 16 | PFFPP | Eu noto que aqui há raiva. Eu noto que aqui há uma lembrança dolorida. Eu noto que aqui há um pensamento  | Os balões de exemplo estão juntos, mas “Tente fazer isso” perde o enunciado da ação que continua no quadro. |
| C `OPAS_ESTRESSE#p16#4` | 16 | PPPPP | Para começar a dar nomes, comece dizendo silenciosamente “Aqui há um pensamento” ou “Aqui há uma emoção”. | A instrução de nomear, o qualificador “geralmente” e cinco exemplos ficam juntos. O comando do quadro seguinte forma outra unidade. |
| B `OPAS_ESTRESSE#p17#7` | 17 | PFFFP | Algumas coisas podem atrapalhar a prática dessas ferramentas. Talvez você esteja sentindo... Você também  | Introduz os obstáculos, mas a extração intercala dois balões, achata a lista e deixa a resposta prática para depois. |
| C `OPAS_ESTRESSE#p17#8` | 17 | FFFFP | Muito cansaço Muita tristeza Ou raiva Ou medo Ou talvez não queira se dar ao trabalho. ISSO TUDO É UMA BE | Tem os três verbos da resposta, mas começa sem o enunciado dos obstáculos e mistura exemplos de emoções e pensamentos. |
| B `OPAS_ESTRESSE#p23#3` | 23 | FFPFP | É isso mesmo! Há mais uma habilidade muito útil a aprender para ajudar com o estresse. Antes de passar pa | A confirmação inicial perde a fala anterior. Preserva “pelo menos um ou dois dias”. A URL quebrada é ruído dentro do chunk. |
| C `OPAS_ESTRESSE#p23#2` | 23 | FFPFP | Mas posso zelar por mim e pelos outros mesmo assim. Sim! É isso mesmo! Há mais uma habilidade muito útil  | “Mesmo assim” perde as duas frases que descrevem a dificuldade. Mantém a duração e carrega a mesma URL quebrada. |
| B `OPAS_ESTRESSE#p27#4` | 27 | FFPPP | o leiam novamente, indo mais devagar para apreciar as ideias e praticar as técnicas. É essencial praticar | Começa em “o leiam novamente”, sem a primeira leitura. Mantém as circunstâncias de uso do guia. |
| C `OPAS_ESTRESSE#p27#3` | 27 | PPPPP | Outra opção é que eles leiam o livro todo de uma vez, aplicando o que conseguirem, e depois o leiam novam | Preserva primeira leitura, releitura e prática. “Outra opção” remete à anterior, mas a opção em si é executável. |
| C `OPAS_ESTRESSE#p5#1` | 5 | PPPPP | Outra opção é ler o livro todo de uma vez, aplicando o que você conseguir, e depois lê-lo novamente, indo | A opção de leitura e o contexto de prática são compreensíveis. A orientação de procurar ajuda está inteira em outro chunk. |
| B `OPAS_ESTRESSE#p5#1` | 5 | FFPPF | praticar os exercícios e usar o que aprendeu nos dias entre uma seção e outra. Outra opção é ler o livro  | A repetição inicia em “praticar os exercícios”, a cauda de uma estratégia anterior. A opção seguinte está completa. |
| C `OPAS_ESTRESSE#p27#2` | 27 | PPPPP | Os fatores que causam a adversidade precisam ser abordados, mas também é necessário proteger e apoiar a s | Preserva no mesmo período abordar causas da adversidade e também apoiar a saúde mental. |
| B `OPAS_ESTRESSE#p27#3` | 27 | FFPPF | seções, cada uma com uma ideia e uma técnica nova para lidar com o estresse. Elas são fáceis de aprender  | Começa em “seções,” sem número nem início da frase. O final sobre releitura está completo e há sobreposição nas duas pontas. |
| B `BIG5_MARCADORES_2012#p5#0` | 5 | PPPPF | Discussão O objetivo do presente estudo foi elaborar uma versão reduzida dos marcadores para a avaliação  | O objetivo, seleção e resultado formam uma unidade. “Personali - dade” e “ex - pectativas” vêm da quebra tipográfica. |
| C `BIG5_MARCADORES_2012#p5#0` | 5 | PPPPF | Discussão O objetivo do presente estudo foi elaborar uma versão reduzida dos marcadores para a avaliação  | Mesmo texto de B. O recorte está completo e conserva a hifenização da extração. |
| B `BIG5_MARCADORES_2012#p1#14` | 1 | FFPPF | teorias personológicas da época (John, Angleitner, & Ostendorf, 1988). No entanto, em 1949, Donald Fiske, | Começa com cauda de citação repetida e termina em “relataram”. A página seguinte contém o objeto da frase. |
| C `BIG5_MARCADORES_2012#p1#12` | 1 | PFPPP | No entanto, em 1949, Donald Fiske, com o objetivo de reduzir a personalidade a um conjunto parcimonioso d | Começa com frase íntegra sobre Fiske, mas a afirmação seguinte fica sem objeto até a próxima página. |
| B `ERQ_IDOSOS#p9#0` | 9 | FFPFF | 18 lações entre regulação emocional e indicadores mais amplos de adaptação na velhice, tais como variávei | O número editorial “18” aparece antes de “lações”. A palavra começa como “re-” na folha anterior. |
| C `ERQ_IDOSOS#p9#0` | 9 | FFPFF | 18 lações entre regulação emocional e indicadores mais amplos de adaptação na velhice, tais como variávei | A mesma quebra de palavra entre páginas e o mesmo número editorial ocorrem em C. |
| B `OLIVEIRA_2013_NORMAS#p7#0` | 7 | PFPPP | Tabela 1. Média e Desvios Padrão para julgamentos de valência e alerta de palavras em língua portuguesa. | A legenda identifica a tabela, mas é uma unidade insuficiente para extrair dado ou relacionar valor, palavra e coluna. |
| C `OLIVEIRA_2013_NORMAS#p7#0` | 7 | PFPPP | Tabela 1. Média e Desvios Padrão para julgamentos de valência e alerta de palavras em língua portuguesa. | Mesmo texto de B. A tabela está visível na página física, fora deste chunk. |
| B `OLIVEIRA_2013_NORMAS#p3#17` | 3 | FFPFF | 5,48, mostrando, portanto, um nível mais alto de alerta para a maioria das palavras. O cruzamento da dist | Começa no valor “5,48” sem seu referente e termina em “níveis superiores”. Há hifens de extração. |
| C `OLIVEIRA_2013_NORMAS#p3#15` | 3 | PFPFF | O cruzamento da distribuição entre os julgamentos de alerta e valência pode ser observada no “espaço afet | Retira o valor solto, mas a relação entre valência e alerta continua na próxima página. “Bra-dley” permanece. |
| B `OPAS_ESTRESSE#p6#0` | 6 | PPPFF | PARTE 1: POR OS PÉS NO CHÃO 2 2 Part 1: Grounding PARTE 1: POR OS PÉS NO CHÃO 3 Este livro é para ajudar  | As categorias ainda são reconhecíveis, mas exemplos visuais viram lista corrida. Há títulos duplicados e números editoriais. |
| C `OPAS_ESTRESSE#p6#1` | 6 | PPPFP | Este livro é para ajudar você a lidar com o ESTRESSE Estresse significa sentir-se preocupado(a) ou ameaça | Exclui os títulos e números deste chunk. A extração ainda apaga os limites entre os itens ilustrados. |
| B `OPAS_ESTRESSE#p13#9` | 13 | FFFFP | aconteceu, VOLTO A ME CONCENTRAR na respiração, dando a ela toda minha atenção. Exercicío 3: https://who. | Começa em “aconteceu”, perde o gatilho e inclui URL com espaços. O PDF tem a fala de retorno em outro bloco visual. |
| C `OPAS_ESTRESSE#p13#13` | 13 | FFPFP | O ideal é praticar as habilidades desta seção durante pelo menos um dia ou dois antes de passar para a pr | Preserva recomendação de duração e a frase com “isso aconteceu”, mas junta blocos das duas metades da folha e URL fragmentada. |
| B `SCHERER_2005#p2#0` | 2 | FFPPP | progre`s en termes de the´orie et de recherche se re´ve`le difﬁcile et il est vraisemblable que l’on assi | Começa na continuação do resumo francês da página anterior. O sujeito da primeira oração ficou antes do limite. |
| C `SCHERER_2005#p2#0` | 2 | FFPPP | progre`s en termes de the´orie et de recherche se re´ve`le difﬁcile et il est vraisemblable que l’on assi | Mesmo trecho de B. A continuidade do resumo é visível nas folhas 1 e 2. |
| B `SCHERER_2005#p23#6` | 23 | FFFPP | describe the experience). While there are some standardized instruments of this kind (e.g. Izard’s Differ | Começa com parêntese residual e termina no meio da justificativa que qualifica a interpretação dos resultados. |
| C `SCHERER_2005#p23#4` | 23 | PPPPF | Methods vary on whether respondents are to respond on only the most pertinent emotion scale, to respond o | Descreve as opções de resposta junto da exceção “none or 0”. Mantém “appro-priate” da extração. |
| B `ZANON_2013#p1#0` | 1 | PFPFP | Psico-USF, Bragança Paulista, v. 18, n. 2, p. 193-202, maio/agosto 2013 193 Disponível em www.scielo.br D | Identifica o artigo, mas só contém expediente e autoria. Periódico e URL dominam o início. |
| C `ZANON_2013#p1#1` | 1 | FFPFP | Cristian Zanon – Universidade São Francisco, Itatiba, Brasil Micheline Roat Bastianello – Universidade Fe | Isola autores e afiliações, retirando título e assunto. É rastreável como bloco editorial. |
| B `ZANON_2013#p3#13` | 3 | FFPPP | meu ideal” e “Até agora eu tenho conseguido as coisas importantes que eu quero na vida”. Essa escala apre | Começa no fim de um exemplo e termina em “Ambas as escalas acima”, cuja continuação está na página seguinte. |
| C `ZANON_2013#p3#11` | 3 | PPPPP | Escala de Satisfação de Vida (Giacomoni & Hutz, 1997) Essa escala avalia o construto de satisfação de vid | Nomeia e explica a escala, com exemplo e consistência interna; o recorte forma uma unidade sobre o instrumento. |
| B `OPAS_ESTRESSE#p5#2` | 5 | FFPPF | ou em qualquer outra situação na qual você consiga encontrar um momento para se concentrar no cuidado pes | Mantém a condição e a ação de buscar ajuda, mas inicia com a cauda sobre onde praticar, repetida de B anterior. |
| C `OPAS_ESTRESSE#p5#2` | 5 | PPPPP | Se você acha que fazer os exercícios deste livro não é suficiente para lidar com o estresse, procure ajud | Mantém condição e encaminhamento juntos num trecho autônomo. |
| B `OPAS_ESTRESSE#p17#6` | 17 | FFPFP | cama à noite sem conseguir dormir, pratique desacelerar e conectar-se com o seu corpo. Isso provavelmente | O parêntese sobre sono permanece, mas o começo corta a condição e o fim abre outro tópico no meio da lista. |
| C `OPAS_ESTRESSE#p17#7` | 17 | FFFFF | Isso provavelmente não vai fazer você dormir (embora às vezes isso possa acontecer), mas vai ajudar você  | Preserva a ressalva interna, mas começa em “Isso” sem a instrução anterior. A condição de aplicação ficou fora, e a URL e outro balão mudam o assunto. |
| B `OPAS_ESTRESSE#p11#5` | 11 | FFPPF | ao seu redor que você pode ver e escutar e tocar e cheirar e saborear. E você também pode usar seu corpo  | Abre na cauda sobre os sentidos, mas preserva a negação e a finalidade na mesma frase. A cauda vem do overlap. |
| C `OPAS_ESTRESSE#p11#5` | 11 | PPPPP | Aterrar-se não faz as tempestades emocionais desaparecerem, apenas lhe protege até que a tempestade passe | Mantém a metáfora, a negação e a finalidade juntas. “Ser livrar” já aparece na extração bruta. |

## Pendências para revisão humana

- Revisar primeiro OPAS folhas 5, 9, 11, 16, 17 e 23 com o PDF lado a lado. Ler o chunk sozinho, depois o trecho anterior e o seguinte. Localizar o referente de “isso” e “mesmo assim”, ligar a condição à ação e reconstruir a ordem dos balões antes de aprovar.
- Em artigos, conferir as transições entre páginas de ERQ, BIG5, Scherer e Oliveira. Em Oliveira, abrir a tabela original e testar se um valor realmente pode ser atribuído à palavra e à coluna corretas. Em Zanon, distinguir o assunto do artigo do expediente e das afiliações.
- Validar o contexto efetivamente entregue ao A1 quando a resposta depender de uma ressalva. A amostra julga os chunks. A qualidade das respostas do agente ficou fora desta rodada.

## Handoff

No repositório local, os três caminhos relativos à raiz são:

- `QA_Equilibrium/05_Avaliacao_RAG/RESULTADO_AUDITORIA_SEMANTICA.md`
- `QA_Equilibrium/05_Avaliacao_RAG/AMOSTRAS_AUDITORIA_SEMANTICA.json`
- `QA_Equilibrium/05_Avaliacao_RAG/AMOSTRAS_AUDITORIA_SEMANTICA.csv`

Para levar a evidência ao chat **Testes Agente - Equilibrium**, copie e cole este Markdown. Os dados locais do Work precisam desse envio explícito. A rodada não gerou commit nem publicação.
