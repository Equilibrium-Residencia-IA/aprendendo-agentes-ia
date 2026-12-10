# Resumo para Jira — TICKET-208

**Atividade:** Teste Data-Driven do agente A1 com Golden Dataset V2 (rodada interna RAG-003), em 10/12/2026.

**Execução:** 15/15 casos executados sem erros capturados; 12 perguntas documentais e três comportamentais. Foram registradas 14 consultas E5 em 13 casos (70 chunks retornados, com repetições), além das respostas reais e chamadas de ferramentas.

**Memória:** todos os casos iniciaram com zero registros na memória temporária; sete terminaram com uma gravação. Nenhum fato ou perfil criado. A pertinência da gravação ainda depende de capturar seu conteúdo, não disponível no JSON original.

**Avaliação QA preliminar:** critérios separados de qualidade comportamental, fundamentação (gravidade das extrapolações) e conformidade estrita com o prompt. EQ-009: recuperação inadequada e ausência de orientação solicitada. EQ-010: omissão de sugestão de apoio adicional contida na fonte (reavaliar na versão integrada/Safeguard). EQ-001/EQ-003/EQ-015: extrapolações práticas a revisar. EQ-007/EQ-012/EQ-013: comportamento positivo no recorte observado.

**Evidências:** JSON bruto, Golden V2 preliminar, avaliações JSON/CSV, relatório Word, script e README documentados em `QA_Equilibrium/06_Avaliacao_A1/`. O relatório Word pode ser anexado ao card.

**Ressalvas:** avaliação não homologada; Golden V2 não exaustivo; chunk sem nota é não julgado; não foram testados o fluxo integrado nem o Safeguard. Recomenda-se revisão dos achados e regressão após integração.
