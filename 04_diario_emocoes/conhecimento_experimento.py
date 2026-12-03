"""Comparação local de chunking, sem abrir a base do aplicativo."""

import argparse
from collections import Counter
from bisect import bisect_right
from hashlib import sha256
import json
from pathlib import Path
import re
from math import ceil
from statistics import median

import chromadb
from pypdf import PdfReader
import torch

import armazenamento
from conhecimento import CHUNK_SIZE, _util, buscar, dividir, ler_pdf

# Página física -> (assinatura das linhas não vazias, início e fim da remoção, motivo).
# A assinatura protege contra mudanças na extração. Os intervalos são [início, fim).
CORTES = {
    "SCHERER_2005": {
        31: ("ae5eb6fc6ff33439", 0, 45, "biografia e referências"),
        32: ("dac51b05f12363fc", 0, 49, "referências"),
        33: ("a15242b926d92cbd", 0, 50, "referências"),
        34: ("0e6dee3aa3c316a2", 0, 49, "referências"),
        35: ("ab2c28486e1b879c", 0, 18, "referências"),
    },
    "ZANON_2013": {
        7: ("6d459a98e72eb380", 47, 107, "referências"),
        8: ("972c30cb4c0c91fb", 0, 97, "referências e datas editoriais"),
        9: ("a2d520194acc2651", 0, 24, "créditos e dados dos autores"),
    },
    "BIG5_MARCADORES_2012": {
        5: ("ebceaffa50d53016", 84, 92, "referências antes da Tabela 2"),
        6: ("284b398f50556948", 0, 108, "referências"),
        7: ("884b16adaad76cbe", 0, 32, "referências e datas editoriais"),
    },
    "ERQ_IDOSOS": {9: ("b9bd9ac55f66c848", 5, 124, "referências e datas editoriais")},
    "OPAS_ESTRESSE": {
        3: ("bf9ef22ed2acf07c", 0, 79, "créditos editoriais e sumário"),
        4: ("231329012404fde6", 22, 39, "agradecimentos"),
    },
    "OLIVEIRA_2013_NORMAS": {
        5: ("b3859465b7e9458a", 2, 120, "referências"),
        6: ("e14facd513cbddb6", 0, 37, "referências e datas editoriais"),
    },
}
_MARGEM = re.compile(
    r"Psico-USF, Bragança Paulista|Psic\.: Teor\. e Pesq\., Brasília|"
    r"^Psicologia: Reflexão e Crítica, 26\(1\), 10-18\.$|"
    r"Social Science Information Vol 44|^Scherer Trends and developments: research on emotions|"
    r"^\s*\d*\s*Zanon, C\. & cols\. Escala de afetos positivos e negativos(?:\s+\d+)?$|"
    r"^(?:Marcadores Reduzidos|N Hauck Filho et al\.|NR Oliveira et al\.|"
    r"Normas de Alerta e Valência para Palavras)$"
)
_FRASE = re.compile(r"(?<=[.!?]) +(?=[A-ZÀ-ÖØ-Þ])")
CONSULTAS = (
    "Como o guia define estresse e descreve seus efeitos?",
    "O que o artigo investiga sobre afetos positivos e negativos?",
    "Qual a diferença entre valência e alerta no estudo de palavras?",
    "Quais são as limitações da amostra dos marcadores dos Cinco Grandes Fatores?",
    "Como o ERQ distingue reavaliação cognitiva de supressão?",
)


def limpar_paginas(paginas, fonte_id):
    """Retorna o texto de cada página e todas as remoções auditáveis."""
    linhas_por_pagina = [p.splitlines() for p in paginas]
    margens = Counter()
    for linhas in linhas_por_pagina:
        visiveis = [l.strip() for l in linhas if l.strip()]
        margens.update({re.sub(r"\d+", "#", l) for l in visiveis[:2] + visiveis[-2:] if _MARGEM.search(l)})

    for numero, linhas in enumerate(linhas_por_pagina, 1):
        posicoes = [i for i, linha in enumerate(linhas) if linha.strip()]
        visiveis = [linhas[i].strip() for i in posicoes]
        removidas = {}
        corte = CORTES.get(fonte_id, {}).get(numero)
        aviso = None
        if corte:
            assinatura, inicio, fim, motivo = corte
            if sha256("\n".join(visiveis).encode()).hexdigest().startswith(assinatura):
                removidas.update(dict.fromkeys(posicoes[inicio:fim], motivo))
            else:
                aviso = "Extração diferente da revisada. Trecho mantido."

        for i in set(posicoes[:2] + posicoes[-2:]):
            linha = linhas[i].strip()
            if _MARGEM.search(linha) and margens[re.sub(r"\d+", "#", linha)] >= 3:
                removidas.setdefault(i, "cabeçalho ou rodapé repetido")
        antes = "\n".join(linhas)
        depois = "\n".join(linha for i, linha in enumerate(linhas) if i not in removidas)
        yield antes, depois, [
            {"linha": i + 1, "texto": linhas[i], "motivo": removidas[i]} for i in sorted(removidas)
        ], aviso


def texto_e_blocos(pagina):
    # Mantém o hífen da fonte. Só elimina a quebra depois de hífen entre letras.
    pagina = re.sub(r"(?<=[^\W\d_])- *\n *(?=[a-zà-öø-ÿ])", "-", pagina)
    blocos = [" ".join(bloco.split()) for bloco in re.split(r"\n\s*\n", pagina) if bloco.strip()]
    return " ".join(blocos), blocos


def janelas(texto, overlap):
    inicio = 0
    while inicio < len(texto):
        fim = min(inicio + CHUNK_SIZE, len(texto))
        yield inicio, fim
        if fim == len(texto):
            break
        inicio = fim - overlap


def limites(blocos):
    inicio = 0
    for bloco in blocos:
        fim_bloco = inicio + len(bloco)
        if len(bloco) <= CHUNK_SIZE:
            yield inicio, fim_bloco
        else:
            # Um parágrafo grande cai para frases, e frases longas para palavras.
            fronteiras = [m.start() for m in _FRASE.finditer(bloco)] + [len(bloco)]
            local = 0
            while local < len(bloco):
                maximo = min(local + CHUNK_SIZE, len(bloco))
                fim = max((b for b in fronteiras if local < b <= maximo), default=0)
                if not fim:
                    corte = bloco.rfind(" ", local + 1, maximo + 1)
                    fim = corte if corte > local else maximo
                yield inicio + local, inicio + fim
                local = fim
                while local < len(bloco) and bloco[local] == " ":
                    local += 1
        inicio = fim_bloco + 1


def verificar(texto, intervalos, overlap=None):
    coberto = 0
    for inicio, fim in intervalos:
        if not 0 <= inicio < fim <= len(texto):
            raise ValueError("Intervalo de chunk inválido")
        if texto[coberto:inicio].strip() or fim <= coberto:
            raise ValueError("Chunk sem avanço ou lacuna em conteúdo de página")
        if overlap is not None and coberto and coberto - inicio != overlap:
            raise ValueError("Sobreposição diferente da configurada")
        coberto = fim
    if texto[coberto:].strip():
        raise ValueError("Página parcialmente coberta")


OVERLAP_TOKENS = 20


def token_ids(modelo, textos, especiais=True):
    # Transformer.tokenize aplica strip antes de chamar o tokenizer.
    return modelo.tokenizer(
        [texto.strip() for texto in textos], add_special_tokens=especiais,
        truncation=False, verbose=False,
    )["input_ids"]


def segmentar(texto, blocos, cabe, overlap=0):
    """Usa limites de bloco, frase e palavra, nessa ordem de preferência."""
    if not texto.strip():
        return
    paragrafos = []
    posicao = 0
    for bloco in blocos:
        posicao += len(bloco)
        paragrafos.append(posicao)
        posicao += 1
    frases = sorted(set(paragrafos) | {m.start() for m in _FRASE.finditer(texto)})
    palavras = [m.end() for m in re.finditer(r"\S+", texto)]
    inicios = [m.start() for m in re.finditer(r"\S+", texto)]
    inicio = coberto = 0
    while texto[coberto:].strip():
        candidatos = palavras[bisect_right(palavras, coberto):]
        maximo = coberto
        for fim in candidatos:
            if not cabe(texto[inicio:fim]):
                break
            maximo = fim
        if maximo == coberto:
            if inicio < coberto:
                inicio = coberto
                continue
            fim_palavra = candidatos[0]
            for fim in range(coberto + 1, fim_palavra + 1):
                if not cabe(texto[inicio:fim]):
                    break
                maximo = fim
        if maximo == coberto:
            raise ValueError("O orçamento não comporta o próximo caractere")
        if maximo == len(texto):
            yield inicio, maximo
            break
        fim = maximo
        for fronteiras in (paragrafos, frases):
            indice = bisect_right(fronteiras, maximo) - 1
            if indice >= 0 and fronteiras[indice] > coberto:
                fim = fronteiras[indice]
                break
        yield inicio, fim
        anterior = inicio
        coberto = fim
        inicio = fim
        if overlap:
            for candidato in reversed(inicios[bisect_right(inicios, anterior):bisect_right(inicios, fim)]):
                if not overlap(texto[candidato:fim]):
                    break
                inicio = candidato


def auditar_tokens(modelo, registros):
    linhas = []
    for inicio in range(0, len(registros), 64):
        lote = registros[inicio:inicio + 64]
        textos = [r["texto"] for r in lote]
        completos = token_ids(modelo, textos)
        texto_ids = token_ids(modelo, textos, especiais=False)
        entrada = modelo.tokenize(textos)
        for registro, inteiro, puro, ids, mascara in zip(
            lote, completos, texto_ids, entrada["input_ids"], entrada["attention_mask"], strict=True,
        ):
            efetivo = ids[mascara.bool()].tolist()
            if efetivo != inteiro and len(efetivo) >= len(inteiro):
                raise ValueError(f"Tokenização divergente em {registro['id']}")
            linhas.append({
                "id": registro["id"], "texto_tokens": len(puro), "especiais": len(inteiro) - len(puro),
                "total_tokens": len(inteiro), "encoder_tokens": len(efetivo),
                "truncado": efetivo != inteiro,
            })
    def distribuicao(campo):
        valores = sorted(linha[campo] for linha in linhas)
        return {"max": valores[-1], **{
            f"p{p}": valores[ceil(p * len(valores) / 100) - 1] for p in (50, 90, 95, 99)
        }}
    return {
        "total": len(linhas), "texto": distribuicao("texto_tokens"),
        "com_especiais": distribuicao("total_tokens"),
        "acima_limite": sum(linha["total_tokens"] > modelo.max_seq_length for linha in linhas),
        "truncados": sum(linha["truncado"] for linha in linhas),
        "por_chunk": linhas,
    }


def gravar(colecao, registros):
    for inicio in range(0, len(registros), 128):
        lote = registros[inicio:inicio + 128]
        documentos = [r["texto"] for r in lote]
        colecao.add(
            ids=[r["id"] for r in lote],
            documents=documentos,
            embeddings=armazenamento.embed(documentos),
            metadatas=[r["meta"] for r in lote],
        )
    salvos = colecao.get(include=["documents", "metadatas"])
    esperado = {r["id"]: (r["texto"], r["meta"]) for r in registros}
    if list(sorted(salvos["ids"])) != sorted(esperado) or any(
        esperado[id_] != (doc, meta)
        for id_, doc, meta in zip(salvos["ids"], salvos["documents"], salvos["metadatas"], strict=True)
    ):
        raise ValueError(f"Verificação de gravação falhou para {colecao.name}")


def executar(args, recursos, fontes):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", required=True, type=Path)
    parser.add_argument("--recursos", default=recursos, type=Path)
    parser.add_argument("--overlap", default=200, type=int, help="caracteres compartilhados por janelas adjacentes")
    parser.add_argument("--so-auditoria", action="store_true", help="valida os chunks sem criar índices")
    opcoes = parser.parse_args(args)
    if not 0 <= opcoes.overlap < CHUNK_SIZE:
        parser.error("--overlap deve estar entre 0 e 499")
    saida = opcoes.saida.resolve()
    if any(saida.is_relative_to(p.resolve()) for p in (armazenamento.STATE_DIR, opcoes.recursos)):
        parser.error("Escolha uma pasta nova fora de state e dos PDFs")
    saida.mkdir(parents=True, exist_ok=False)

    torch.set_num_threads(4)
    armazenamento.embed(["Verificação do encoder."])
    modelo = armazenamento._modelo
    especiais = modelo.tokenizer.num_special_tokens_to_add(pair=False)

    def cabe(texto):
        return len(token_ids(modelo, [texto])[0]) <= modelo.max_seq_length

    def overlap_b(texto):
        return len(token_ids(modelo, [texto], especiais=False)[0]) <= OVERLAP_TOKENS

    originais = {"legado": [], "caracteres": [], "paragrafos": []}
    variantes = {nome: [] for nome in originais}
    auditoria = []
    vistos = set()
    for pdf in sorted(opcoes.recursos.rglob("*.pdf")):
        fonte = fontes.get(pdf.name)
        if not fonte:
            auditoria.append({"arquivo": str(pdf), "aviso": "PDF fora do catálogo"})
            continue
        fonte_id = fonte["id"]
        if fonte_id in vistos:
            raise ValueError(f"Fonte duplicada: {fonte_id}")
        vistos.add(fonte_id)
        arquivo = pdf.relative_to(opcoes.recursos).as_posix()
        hash_pdf = sha256(pdf.read_bytes()).hexdigest()
        paginas = [p.extract_text() or "" for p in PdfReader(pdf).pages]
        base = {"fonte_id": fonte_id, "arquivo": arquivo, "sha256": hash_pdf,
                **{k: fonte[k] for k in ("titulo", "funcao", "limitacao")}}
        for n, chunk in enumerate(c for c in dividir(ler_pdf(pdf)) if _util(c)):
            id_original = f"{fonte_id}#{n}"
            originais["legado"].append({"id": id_original, "texto": chunk, "meta": {**base, "chunk": n}})
            intervalos = [(0, len(chunk))]
            if not cabe(chunk):
                intervalos = list(segmentar(chunk, [chunk], cabe))
                verificar(chunk, intervalos)
            for parte, (inicio, fim) in enumerate(intervalos):
                registro = variantes["legado"]
                numero = registro[-1]["meta"]["chunk"] + 1 if registro and registro[-1]["meta"]["fonte_id"] == fonte_id else 0
                registro.append({"id": f"{fonte_id}#{numero}", "texto": chunk[inicio:fim],
                                 "meta": {**base, "chunk": numero, "chunk_original": n,
                                          "parte": parte, "inicio": inicio, "fim": fim}})
        for pagina, (antes, depois, removidas, aviso) in enumerate(limpar_paginas(paginas, fonte_id), 1):
            texto, blocos = texto_e_blocos(depois)
            auditoria.append({"fonte_id": fonte_id, "arquivo": arquivo, "sha256": hash_pdf,
                              "pagina": pagina, "antes": antes, "depois": depois, "normalizado": texto,
                              "removidas": removidas, "aviso": aviso})
            cortes = {
                "caracteres": list(segmentar(texto, blocos, cabe, overlap_b)),
                "paragrafos": [],
            }
            posicao = 0
            for bloco in blocos:
                cortes["paragrafos"].extend(
                    (posicao + inicio, posicao + fim)
                    for inicio, fim in segmentar(bloco, [bloco], cabe)
                )
                posicao += len(bloco) + 1
            for nome, antes_intervalos in (
                ("caracteres", list(janelas(texto, opcoes.overlap))), ("paragrafos", list(limites(blocos))),
            ):
                for destino, intervalos in ((originais, antes_intervalos), (variantes, cortes[nome])):
                    verificar(texto, intervalos)
                    for n, (inicio, fim) in enumerate(intervalos):
                        meta = {**base, "pagina": pagina, "inicio": inicio, "fim": fim, "chunk": n}
                        destino[nome].append({"id": f"{fonte_id}#p{pagina}#{n}",
                                              "texto": texto[inicio:fim], "meta": meta})
    if not vistos or any(not registros for registros in variantes.values()):
        raise ValueError("Corpus sem texto para uma ou mais variantes")

    def salvar(nome, dados):
        (saida / nome).write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")

    salvar("paginas.json", auditoria)
    salvar("chunks.json", variantes)
    medicao = {
        "modelo": armazenamento.MODELO_EMBEDDING, "max_seq_length": modelo.max_seq_length,
        "tokenizer_model_max_length": modelo.tokenizer.model_max_length,
        "max_position_embeddings": modelo[0].auto_model.config.max_position_embeddings,
        "revisao": modelo.tokenizer.init_kwargs.get("_commit_hash"),
        "especiais": especiais, "orcamento_texto": modelo.max_seq_length - especiais,
        "overlap_b_tokens_max": OVERLAP_TOKENS, "variantes": {},
    }
    for nome, registros in variantes.items():
        antes = auditar_tokens(modelo, originais[nome])
        depois = auditar_tokens(modelo, registros)
        amostras = []
        posicoes = sorted(
            (i for i, linha in enumerate(antes["por_chunk"]) if linha["truncado"]),
            key=lambda i: antes["por_chunk"][i]["total_tokens"], reverse=True,
        )[:3]
        for i in posicoes:
            original = originais[nome][i]
            meta = original["meta"]
            relacionados = [
                {"registro": r, "tokens": t} for r, t in zip(registros, depois["por_chunk"], strict=True)
                if r["meta"]["fonte_id"] == meta["fonte_id"] and (
                    r["meta"]["chunk_original"] == meta["chunk"] if nome == "legado" else
                    r["meta"]["pagina"] == meta["pagina"] and r["meta"]["inicio"] < meta["fim"]
                    and meta["inicio"] < r["meta"]["fim"]
                )
            ]
            amostras.append({"antes": original, "tokens_antes": antes["por_chunk"][i], "depois": relacionados})
        medicao["variantes"][nome] = {"antes": antes, "depois": depois, "amostras": amostras}
    salvar("auditoria_tokens.json", medicao)
    for nome, dados in medicao["variantes"].items():
        if dados["depois"]["truncados"] or dados["depois"]["acima_limite"]:
            raise ValueError(f"Chunks fora da janela em {nome}; indexação interrompida")
    if opcoes.so_auditoria:
        return
    cliente = chromadb.PersistentClient(path=str(saida / "chroma"))
    relatorio = {"modelo": armazenamento.MODELO_EMBEDDING, "tamanho": CHUNK_SIZE,
                 "overlap": opcoes.overlap, "colecoes": {}}
    for nome, registros in variantes.items():
        print(f"Indexando {nome}: {len(registros)} chunks", flush=True)
        colecao = cliente.create_collection(f"experimento_{nome}", metadata={"hnsw:space": "cosine"})
        gravar(colecao, registros)
        documentos = [r["texto"] for r in registros]
        tamanhos = [len(d) for d in documentos]
        consultas = {
            consulta: [{"texto": doc, "meta": meta, "score": score}
                       for doc, meta, score in buscar(colecao, consulta, min_score=0)]
            for consulta in CONSULTAS
        }
        relatorio["colecoes"][nome] = {
            "total": colecao.count(), "por_fonte": dict(Counter(r["meta"]["fonte_id"] for r in registros)),
            "mediana_caracteres": median(tamanhos), "max_caracteres": max(tamanhos),
            "limite_tokens": modelo.max_seq_length,
            "acima_limite_tokens": medicao["variantes"][nome]["depois"]["acima_limite"],
            "consultas": consultas,
        }
        salvar("resultado.json", relatorio)
    print(saida)
