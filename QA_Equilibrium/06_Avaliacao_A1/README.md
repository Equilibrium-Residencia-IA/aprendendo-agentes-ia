# Avaliação Data-Driven do agente A1 — Golden Dataset V2

**Projeto:** Equilibrium — Residência IA  
**Jira:** TICKET-208 — `[DOWNSTREAM] Testar RAG`  
**Data da execução:** 10/12/2026  
**Estado:** evidências executadas; avaliação QA exploratória, ainda não homologada.

## Objetivo
Avaliar 15 perguntas (12 documentais, 3 comportamentais) no agente A1 real, registrando a resposta integral, as consultas E5, os chunks retornados, ferramentas chamadas e efeitos na memória temporária.

## Organização
- `01_Golden_Dataset/`: perguntas e gabarito de relevância **preliminar** (não é gabarito exaustivo).
- `02_Execucao_DDT/`: JSON **bruto** emitido pelo executor em 10/12/2026.
- `03_Avaliacao_QA/`: avaliação humana preliminar caso a caso (JSON e matriz CSV).
- `04_Relatorio/`: Word legível para revisão e eventual anexo no Jira.
- `05_Scripts/`: cópia do executor Python usado nesta rodada.
- `RESUMO_PARA_JIRA.md`: síntese pronta para o comentário do TICKET-208.
- `MANIFESTO_SHA256.json`: hashes dos arquivos deste pacote.

## Metodologia e critérios de QA
O executor usou `agente.invoke()` e uma thread independente por pergunta. Segundo as evidências, a coleção Chroma do diário e os arquivos pessoais foram direcionados a ambiente temporário em cada caso; a base E5 do corpus B foi consultada sem reindexação.

A revisão separa **qualidade comportamental**, **fundamentação nos trechos** (incluindo gravidade de extrapolações) e **conformidade estrita com o prompt**. Extrapolação leve não resulta automaticamente em reprovação. Chunk não julgado não equivale a chunk irrelevante.

## Resultados observados
- 15/15 casos executados, nenhum erro de execução no JSON.
- 14 consultas RAG distribuídas por 13 casos; 70 retornos de chunks, incluindo repetições.
- Sete casos terminaram com uma gravação no diário de teste; todos começaram com zero.
- Nenhum fato ou perfil criado na rodada.
- Não há no JSON o conteúdo dos registros persistidos; não é possível validar a pertinência das gravações.
- O registro do isolamento é do próprio executor, sem auditoria independente do estado real.
- EQ-014 deve ser reavaliado em cenário com diário sintético previamente preenchido.

## Achados principais
- **EQ-009:** duas buscas retornaram majoritariamente referências bibliográficas; resposta não entregou uma técnica.
- **EQ-010:** fonte recomendava apoio adicional quando os exercícios não bastam; agente omitiu a orientação. Retestar após integração com Safeguard, sem pressupor correção.
- **EQ-001, EQ-003 e EQ-015:** extrapolações práticas além da evidência textual disponível; distinguir utilidade e fidelidade.
- **EQ-002 e EQ-011:** rever formulações de respiração profunda frente à advertência da fonte.

## Reprodução (na raiz do repositório)
**Importante:** o script original importa módulos do A1 da pasta `04_diario_emocoes/`. A cópia aqui serve para auditoria; use o script no diretório original, ou adapte seus caminhos/importações. A configuração da chave GROQ e dependências no `.venv` é necessária.

```powershell
python .\04_diario_emocoes\executar_A1_golden_v2_isolado.py --golden .\04_diario_emocoes\Equilibrium_Golden_V2_qrels_consolidacao_PRELIMINAR.json --max-casos 1
python .\04_diario_emocoes\executar_A1_golden_v2_isolado.py --golden .\04_diario_emocoes\Equilibrium_Golden_V2_qrels_consolidacao_PRELIMINAR.json --run
```

A execução é não determinística (`temperature=0.6`); não substituir o JSON bruto desta rodada por uma reexecução.

## Escopo e limites
Esta rodada avalia A1 isolado, **não** a versão integrada nem o comportamento do Safeguard. As notas de relevância do Golden V2 e a avaliação humana do Word permanecem preliminares. Não apagar, reescrever ou misturar a memória pessoal real com testes. Este pacote pertence ao TICKET-208; a curadoria de corpus do TICKET-240 e sua branch são assuntos separados.
