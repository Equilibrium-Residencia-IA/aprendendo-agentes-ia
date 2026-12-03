# Equilibrium · Validação da janela de embeddings

Rodada de 03/12/2026 na branch `feature/qa-rag-quality-evaluation`, com os seis PDFs do RAG-002 e o código original do A1 em `4a4df3f`. O módulo experimental da branch foi atualizado localmente. O código do agente, a base original, os índices do piloto anterior e a branch `main` foram preservados. Nenhum commit ou push foi feito nesta rodada.

## 1. O que o encoder recebe

O modelo carregado do cache local foi `paraphrase-multilingual-MiniLM-L12-v2`. A referência local do cache apontava para `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`. O encoder em uso (Sentence Transformers 6.3.0) declarou `max_seq_length = 128` e o tokenizer declarou `model_max_length = 128`. A configuração do backbone declara `max_position_embeddings = 512`. A janela usada no caminho de embedding deste piloto é de 128 posições. A contagem dos tokens especiais de uma sequência retornou 2, deixando até **126 tokens de texto**.

Cada chunk foi tokenizado sem truncamento, com e sem tokens especiais. Em seguida, a sequência com especiais foi comparada, token por token, à sequência devolvida pelo caminho de tokenização do encoder, descartando o padding pela máscara de atenção. As contagens excedentes do piloto foram reproduzidas e corresponderam a truncamento observado. O documento armazenado podia conter o trecho completo mesmo quando seu embedding perdia o final.

## 2. Como foram feitos os cortes

- **A, extração legada.** Mantém a extração, os chunks de origem e o filtro de prosa. Subdivide os chunks que excedem a janela, preferindo frases, depois palavras. A subdivisão não acrescenta overlap ao overlap legado. Os novos metadados identificam o chunk de origem, a parte e seus deslocamentos. O legado usa offsets no chunk de origem e metadados de fonte.
- **B, janelas na página limpa.** Empacota parágrafos quando cabem. Em segmentos longos, prefere fechar na última fronteira de frase que cabe e usa fronteiras de palavra quando necessário. Reaproveita até 20 tokens de texto no início da próxima janela, medidos sobre o sufixo compartilhado. Isso limita a repetição sem cruzar páginas. A soma dos caracteres compartilhados entre vizinhos passou de 140.800 de 382.554 caracteres armazenados (36,8%) para 48.130 de 289.884 (16,6%).
- **C, parágrafos na página limpa.** Cada bloco da limpeza continua independente. Quando excede a janela, é subdividido por frases ou palavras, sem overlap. B e C registram a fonte, o hash do PDF, a página física e os offsets no texto normalizado.

Se uma palavra isolada exceder a janela, o último recurso é dividir por posição no texto. Os limites de frase dependem de pontuação e letra maiúscula. Tabelas, listas e quebras do PDF podem aparecer como prosa contínua. Nenhum conteúdo adicional foi excluído pelo novo chunking. Em B e C, os intervalos cobrem todo o texto normalizado de cada página, exceto separadores em branco. A mantém as exclusões e os limites de fonte do legado. As 103 páginas, incluindo as 990 linhas removidas pela limpeza auditada e os textos antes e depois, coincidiram com a auditoria do piloto. O extrator emitiu avisos sobre fontes CFF sem fontTools. A comparação com o JSON anterior confirmou a mesma extração e limpeza página por página.

## 3. Resultados da auditoria

Estatísticas em tokens totais, incluindo os dois especiais. Os percentis usam o valor observado no posto arredondado para cima.

| Variante | Chunks antes → depois | Truncados antes → depois | p50 antes → depois | p95 antes → depois | Máximo antes → depois |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 582 → 669 | 85 → 0 | 104 → 96 | 143 → 127 | 218 → 128 |
| B | 795 → 767 | 285 → 0 | 123 → 112 | 227 → 128 | 242 → 128 |
| C | 680 → 693 | 99 → 0 | 97 → 108 | 224 → 128 | 246 → 128 |

Na B antiga, o chunk `OPAS_ESTRESSE#p7#1` começava no meio de uma palavra e terminava em “para o futur”. Ele tinha 132 tokens totais e 128 no encoder. Na B nova, os chunks `#p7#2` e `#p7#3` têm 128 e 63 tokens totais. O primeiro agora inclui a palavra inteira que foi cortada no início da janela antiga. O segundo preserva o fim da passagem sobre pensamentos ligados ao futuro. O JSON também mostra os três maiores casos antigos de truncamento de cada variante e os novos trechos que cobrem suas posições.

## 4. Evidências e reprodução

- [Auditoria de tokens](Validacao_tokens_v3/auditoria_tokens.json), [páginas](Validacao_tokens_v3/paginas.json) e [novos chunks](Validacao_tokens_v3/chunks.json) da validação anterior à repetição.
- [Código experimental validado](conhecimento_experimento.py), [script comparativo](piloto_comparativo.py) e [teste das evidências](verificar_auditoria.py).

Na raiz de `aprendendo-agentes-ia`, use a venv existente e uma pasta de saída nova. O modo de auditoria verifica as três variantes e interrompe com erro se algum novo chunk exceder a janela ou chegar truncado ao encoder. Use o script desta rodada para reconstruir o A1 a partir do commit fixado. O argumento `--instante` mantém o horário de São Paulo do prompt original.

```powershell
$env:PYTHONUTF8 = '1'
$env:HF_HUB_OFFLINE = '1'
.\.venv\Scripts\python.exe 04_diario_emocoes/conhecimento.py comparar-chunks --saida QA_Equilibrium/05_Avaliacao_RAG/validacao-nova --so-auditoria
.\.venv\Scripts\python.exe QA_Equilibrium/05_Avaliacao_RAG/verificar_auditoria.py QA_Equilibrium/05_Avaliacao_RAG/RAG-002 QA_Equilibrium/05_Avaliacao_RAG/validacao-nova
.\.venv\Scripts\python.exe QA_Equilibrium/05_Avaliacao_RAG/piloto_comparativo.py . QA_Equilibrium/05_Avaliacao_RAG/repeticao-nova --instante 2026-12-03T00:55
```

## 5. Repetição do RAG-002

A repetição começou depois do passe de auditoria. Os JSONs de páginas, chunks e tokens da repetição são idênticos, byte a byte, aos desse passe. O A1 usou o commit `4a4df3f`, o mesmo hash do prompt, o horário de 03/12/2026 às 00:55 em São Paulo, `openai/gpt-oss-120b`, temperatura 0,6 e estado inicial isolado por variante. A busca usou embeddings normalizados, distância cosseno, Top K 4 e score mínimo 0,30.

Com a consulta fixa, todos os resultados vieram do guia da OPAS. Em A e B, os primeiros resultados orientaram quando ler o guia e descreveram obstáculos à prática. A quarta posição de A e a terceira de B trouxeram exemplos de como nomear uma emoção. Em C, os primeiros resultados trataram das causas do estresse e de como ler o guia. A quarta posição trouxe os passos de notar, nomear e voltar a se concentrar. O exemplo de concentrar toda a atenção numa tarefa doméstica, primeiro na C anterior, ficou fora dos quatro resultados da C nova.

As buscas feitas pelo agente usaram reformulações próprias. Na execução A, os resultados incluíram orientações gerais sobre leitura e prática. Eles não sustentam a frequência de 60 a 90 minutos entre pausas nem a quantidade de três a cinco respirações atribuídas ao guia. Em B, os resultados mencionam a leitura antes de dormir, o contexto do estresse no trabalho e a prática das habilidades. Eles não sustentam a rotina de 10 a 15 minutos, o alongamento ou a música suave sugeridos na resposta.

Na execução C, a referência a alguns minutos por dia para praticar técnicas do guia aparece em `OPAS_ESTRESSE#p27#2`. O protocolo respiratório de quatro segundos por etapa, as pausas de 5 a 10 minutos e a anotação de prioridades antes de dormir ficaram sem suporte nos quatro trechos recuperados. A comparação teve uma resposta por variante com geração estocástica e reformulações diferentes. A avaliação humana permanece pendente. A rodada verificou truncamento e cobertura do corpus, sem calcular métricas de relevância ou de fidelidade.

- [Configuração da repetição](RAG-002-tokens/configuracao.json), [consulta fixa](RAG-002-tokens/busca_controlada.json) e [estatísticas dos índices](RAG-002-tokens/resultado.json).
- [Execução A](RAG-002-tokens/a1_A.json), [execução B](RAG-002-tokens/a1_B.json) e [execução C](RAG-002-tokens/a1_C.json).
