# Normalização local dos PDFs do RAG

Este pacote registra uma primeira revisão dos seis originais de `RAG_resources/`. Cada PDF derivado conserva a imagem de cada folha física, com uma faixa de identificação. A folha 7 de Oliveira foi girada para a leitura da tabela. A camada de texto dos derivados contém apenas a identificação da folha. As correções de transcrição ficam no JSONL por fonte e no histórico local.

## Arquivos

- `PDFs_Normalizados/` guarda o PDF para inspeção e o JSONL editável de cada fonte. Cada registro informa o ID, a página física (a partir de 1), o hash do original e o estado de revisão.
- `Auditoria_Normalizacao/fontes.json` registra a correspondência dos seis arquivos de origem, tamanhos e hashes SHA-256. O nome do PDF de ERQ termina em `Fatores1.pdf`, conforme o mapeamento existente.
- `Auditoria_Normalizacao/revisao.local.json` guarda observações visuais e substituições literais. `manifesto.local.json` registra diferenças por página, hashes e tamanhos dos derivados, versões e erros. `execucao.local.log` guarda avisos da extração.
- `Scripts/normalizar.py` gera os derivados a partir dos originais e da revisão local, com conferência dos hashes antes e depois.

## Reprodução local

Use Python 3.11 ou superior com Pillow, pypdf e ReportLab e Poppler com `pdftoppm` disponível no PATH. As versões usadas constam no manifesto local. A partir desta pasta:

```powershell
python Scripts/normalizar.py --revisao Auditoria_Normalizacao/revisao.local.json
```

A reprodução das mesmas correções requer o arquivo local de revisão. Cada substituição exige uma ocorrência literal única. A geração prepara as seis fontes antes de gravar a saída.

## Revisão e publicação

Todas as páginas permanecem bloqueadas para indexação. Uma futura importação deve aceitar somente registros com `indexavel` igual a `true` e `texto_indexavel` preenchido. `texto_para_revisao` pode conter ordem incorreta, resíduos de extração, caracteres defeituosos ou elementos ausentes. Os diagramas e as tabelas continuam disponíveis em imagem para conferência.

A inspeção visual concentrou-se nas folhas físicas 5, 6, 9, 11, 16, 17, 23 e 27 de OPAS, 8 e 9 de ERQ, 7 de Oliveira, 5 de BIG5 e 1 de Scherer e Zanon. A leitura integral de cada extração e a liberação de trechos para indexação continuam pendentes.

A autorização para redistribuir estes seis derivados permanece sem confirmação. PDFs, transcrições e auditoria com excertos ficam locais e são ignorados pelo Git. A estrutura versionável contém apenas o gerador, metadados de origem e estas instruções.
