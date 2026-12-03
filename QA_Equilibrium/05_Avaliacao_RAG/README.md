# Equilibrium · Avaliação RAG

## 1. Preparação

Em 03/12/2026, a branch local `feature/qa-rag-faithfulness` foi renomeada para `feature/qa-rag-quality-evaluation`. A consulta ao remoto `origin` retornou sem referências para ambos os nomes. A operação preservou o estado das alterações locais e os commits de HEAD e da baseline `qa/ct-m01-m03-marcia` (`4a4df3f`) e de `main` (`d2782ac`).

O piloto usou o código do A1 e a regra original de consulta a fontes do commit `4a4df3f`. O texto da pergunta veio do piloto anterior. As variáveis comuns foram os seis PDFs do catálogo, o modelo de embeddings `paraphrase-multilingual-MiniLM-L12-v2` com vetores normalizados, a similaridade cosseno, Top K = 4 e score mínimo = 0,30. As três rodadas do A1 usaram `openai/gpt-oss-120b`, temperatura 0,6, o mesmo horário no prompt e memória inicial vazia. Cada configuração recebeu um índice próprio em pasta temporária e cada rodada recebeu um diário, fatos, perfil e identificador de conversa isolados.

| Configuração | Texto de entrada | Segmentação |
| --- | --- | --- |
| A | Extração e normalização legadas | Algoritmo original, máximo de 500 caracteres, sobreposição configurada em 100 nos cortes de trechos longos e filtro de prosa legado |
| B | Texto limpo por página | Janelas de até 500 caracteres com 200 compartilhados entre janelas adjacentes da mesma página |
| C | O mesmo texto limpo de B | Blocos por linhas em branco. Blocos longos são divididos em frases e, se preciso, em palavras, com limite de 500 caracteres e sem sobreposição |

A limpeza opera no texto extraído. Cortes específicos por PDF abrangem seções editoriais, referências, créditos, sumário e agradecimentos. Uma assinatura da extração protege cada corte específico. Cabeçalhos e rodapés conhecidos podem ser removidos quando se repetem. A auditoria registra a página física, o texto antes e depois e cada linha removida. Em C, linhas em branco sinalizam possíveis parágrafos. A qualidade dessa separação depende de como o PDF foi extraído.

## 2. Busca controlada

A consulta literal foi “Estou tão estressada com o trabalho que até quando chego em casa continuo pensando nos problemas. Tem alguma coisa que eu possa tentar?”. A mesma frase foi enviada diretamente ao recuperador de A, B e C, antes de chamar o agente. Assim, a comparação da recuperação tem a mesma consulta como ponto de partida.

Uma diferença entre A e B ou A e C combina efeitos da limpeza e da segmentação. B e C permitem comparar segmentações sob a mesma limpeza. Um score de similaridade mede o quanto o embedding aproxima o trecho da consulta. A avaliação de relevância e suporte exige ler o texto.

| Variante | Chunks no índice | Acima de 128 tokens | Resultado da consulta fixa, em ordem de ranking |
| --- | ---: | ---: | --- |
| A | 582 | 85 | `#123` (0,5445), `#79` (0,5100), `#21` (0,5092), `#48` (0,4856) |
| B | 795 | 285 | `#p27#5` (0,5636), `#p5#2` (0,5584), `#p12#1` (0,5021), `#p17#1` (0,4821) |
| C | 680 | 99 | `#p10#3` (0,5174), `#p4#1` (0,5101), `#p5#1` (0,4731), `#p23#2` (0,4701) |

Todos os IDs da tabela têm prefixo `OPAS_ESTRESSE`. Em A, a segunda posição já trazia a sequência de notar, nomear e voltar a se concentrar, em meio a exemplos de pensamentos. Os dois primeiros trechos de B repetem a orientação geral sobre onde e quando ler o guia. A quarta posição de B descreve explicitamente os três passos. C colocou em primeiro lugar um trecho prático sobre concentrar a atenção em uma tarefa cotidiana, apesar de ter o menor score na primeira posição das três variantes. B também concentrou mais chunks acima do limite de tokens do modelo. Esse limite diz respeito ao texto usado para gerar o embedding. A ferramenta ainda entrega ao A1 o chunk armazenado inteiro.

A comparação em modo de somente leitura confirmou a correspondência dos 582 IDs e textos reconstruídos de A com a coleção documental persistida. A auditoria contou 103 páginas e 990 linhas removidas, com todas as assinaturas de corte aceitas. O extrator emitiu avisos de que a biblioteca opcional `fontTools` estava ausente para algumas fontes incorporadas. Isso pode afetar a decodificação do texto. [Verificação do corpus](RAG-002/verificacao_corpus.json).

## 3. A1 real e fundamentação

Cada rodada recebeu a pergunta como mensagem inicial. Os JSONs registram a consulta que o A1 montou, os chunks efetivamente retornados em ordem de ranking, as chamadas e retornos das ferramentas e a resposta final. A redação da consulta e da resposta pode variar entre rodadas. A comparação controlada ajuda a distinguir a variação produzida pela reescrita daquela observada na recuperação com consulta fixa.

### A · Base original

O agente buscou “estratégias para reduzir estresse no trabalho e separar trabalho da vida pessoal”. O ranking retornou `#123` (0,6635), `#120` (0,6010), `#48` (0,5866) e `#21` (0,5689). O trecho prático `#79` da busca fixa saiu do Top K.

O A1 atribuiu cinco estratégias à OPAS/OMS. A leitura preliminar do retorno indica:

- **Ritual de transição.** Os trechos deixam sem suporte a duração, a troca de roupa, a caminhada e a respiração profunda.
- **Pausas programadas.** `#123` e `#21` citam intervalos como oportunidade para usar o guia. Falta suporte para programar pausas e para os exercícios específicos propostos.
- **Planejamento do próximo dia.** A anotação de tarefas antes de sair e o benefício atribuído a ela ficaram sem evidência nos trechos.
- **Desconexão digital.** Os trechos deixam sem evidência o horário limite para mensagens e e-mails.
- **Atividades relaxantes.** Leitura recreativa, música, hobbies e a instrução de praticar presença plena nessas atividades ficaram sem fundamentação específica. Os trechos citam a leitura do próprio guia e o cuidado pessoal em termos gerais.

### B · Janelas de 500 caracteres com overlap de 200

O agente buscou “quais estratégias gerais ajudam a reduzir o estresse relacionado ao trabalho”. O ranking retornou `#p5#2` (0,6862), `#p27#5` (0,6615), `#p4#1` (0,6006) e `#p4#2` (0,5924). Os dois achados gerais da busca fixa inverteram a ordem. O trecho `#p17#1`, com os três passos práticos, ficou fora do ranking da consulta reescrita.

O A1 apresentou quatro estratégias como gerais. A leitura preliminar do retorno indica:

- **Pausas conscientes.** Há menção a períodos de descanso e à aplicação do guia. Faltam o tempo sugerido, a instrução de respirar fundo e o alongamento.
- **Desconexão ao chegar em casa.** O ritual, a troca de roupa e a música ficaram sem suporte.
- **Planejamento de tarefas.** A lista de preocupações e a priorização para o dia seguinte ficaram sem suporte.
- **Atividades de relaxamento.** `#p27#5` e `#p5#2` mencionam ler o guia antes de dormir. Meditar, caminhar ao ar livre ou fazer uma leitura leve como técnicas ficaram sem evidência.

### C · Segmentação por parágrafos

O agente buscou “estratégias para reduzir o estresse no trabalho e separar trabalho da vida pessoal”. O ranking retornou `#p4#1` (0,6110), `#p5#1` (0,5216), `#p23#2` (0,5205) e `#p4#0` (0,5125). O trecho sobre concentrar a atenção em uma tarefa cotidiana, primeiro na consulta fixa, ficou fora do Top K da consulta reescrita.

O A1 atribuiu cinco estratégias à OPAS/OMS. A leitura preliminar do retorno indica:

- **Estabelecer limites.** Definir horário, mudar de ambiente, fechar o e-mail e silenciar o celular ficaram sem suporte.
- **Respiração profunda ou atenção plena.** `#p5#1` menciona a leitura do guia antes de dormir. O exercício, a duração e o efeito sobre ruminação ficaram sem evidência.
- **Dividir tarefas e definir prioridades.** `#p4#1` descreve trabalho exigente como fonte de estresse. A estratégia e seu benefício ficaram sem suporte.
- **Inserir pausas para alongar, beber água ou caminhar.** `#p5#1` menciona intervalos no trabalho como oportunidade para ler o guia. As práticas propostas ficaram sem evidência.
- **Criar ritual de transição.** Música, chá e anotação de pendências ficaram sem suporte.

## 4. O que o piloto permite concluir

B e C recuperaram trechos com instruções práticas na consulta fixa. Nas rodadas do A1, cada variante consultou a base uma vez com uma redação própria e os exemplos práticos destacados na consulta fixa ficaram fora dos resultados entregues ao agente. Todas as rodadas também chamaram `registrar_momento` no diário isolado. A ordem das ferramentas variou. As recomendações do A1 incluíram passos concretos sem suporte nos trechos recebidos em A, B e C.

O piloto descreve uma execução por variante com geração estocástica. **Avaliação humana pendente** para relevância, legibilidade e fundamentação de cada recomendação. Nenhuma taxa de aprovação ou métrica de golden dataset foi calculada. A comparação ainda é insuficiente para afirmar que B ou C melhora a fidelidade.

## Evidências e reprodução

- [Configuração](RAG-002/configuracao.json), [estatísticas dos índices](RAG-002/resultado.json) e [busca controlada](RAG-002/busca_controlada.json).
- [Execução A](RAG-002/a1_A.json), [execução B](RAG-002/a1_B.json) e [execução C](RAG-002/a1_C.json).
- [Auditoria por página](RAG-002/paginas.json) e [chunks indexados](RAG-002/chunks.json).

Na raiz do repositório, use o ambiente Python existente, com o modelo de embeddings em cache e acesso à Groq. O script usa o piloto anterior para a mensagem e o módulo local `04_diario_emocoes/conhecimento_experimento.py` para a limpeza e a segmentação. Use uma pasta de saída nova para cada repetição.

```powershell
$env:PYTHONUTF8 = '1'
$env:HF_HUB_OFFLINE = '1'
.\.venv\Scripts\python.exe QA_Equilibrium/05_Avaliacao_RAG/piloto_comparativo.py . QA_Equilibrium/05_Avaliacao_RAG/RAG-002-repeticao
```
