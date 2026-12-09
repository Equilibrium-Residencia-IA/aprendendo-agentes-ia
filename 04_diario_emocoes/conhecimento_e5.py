
"""Recuperação documental E5 — piloto QA RAG-002.

Usa os corpora e índices A/B/C já calculados.
Não modifica a memória pessoal nem a coleção Chroma.
"""

import hashlib
import json
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer
from torch import chunk

ARQUIVOS = Path(__file__).resolve().parent / "dados_rag"

MODELO = "intfloat/multilingual-e5-base"
REVISAO = "d128750597153bb5987e10b1c3493a34e5a4502a"


# Associa os documentos curados às fontes cadastradas no A1.
FONTES_MD_PDF = {
    "2005-scherer-ssi.md": "2005_Scherer_SSI.pdf",
    "desenvolvimento-e-validacao-de-uma-escala-de-afetos-positivos-e-negativos.md": "Desenvolvimento e validação de uma escala de afetos positivos e negativos.pdf",
    "evidencias-de-validade-de-marcadores-reduzidos-para-a-avaliacao-da-personalidade-2.md": "Evidências de Validade de Marcadores Reduzidos para a Avaliação da  Personalidade no Modelo dos Cinco Grandes Fatores1.pdf",
    "evidencias-de-validade-de-marcadores-reduzidos-para-a-avaliacao-da-personalidade.md": "Evidências de Validade de Marcadores Reduzidos para a Avaliação da  Personalidade no Modelo dos Cinco Grandes Fatores.pdf",
    "fazer-o-que-importa-em-tempo-de-estresse.md": "FAZER O QUE IMPORTA EM TEMPO DE ESTRESSE.pdf",
    "normas-de-alerta-e-valencia-para-908-palavras-da-lingua-portuguesa.md": "Normas de Alerta e Valência para 908 Palavras da Língua Portuguesa.pdf",
}


# Hashes dos artefatos verificados no piloto E5.
HASHES = {
    "A": (
        "ca8abe4e6c40069e65625b302f90019a9ca460f19dd016601160181598f42852",
        "ab140b0b6490a0eabdf772357e98bff96f444bee74073ce116aeac6b65f9d6f9",
    ),
    "B": (
        "ba1c54f595ef7f6740b157012537e65f78262a714772e830eb36fb0c5676c758",
        "a0cd7efd60a7a1afae67c40996f18ab36e7341ea0a576f9e20d6b85136f1cc6b",
    ),
    "C": (
        "c41a807070b278652cd2d1e561f8b689c2b9cf05725a9a5ef7953ee7e30c004a",
        "26603ea39fba0ceb9459128479af1f79049e5ff0d025acf5c9c7b275bd9c0724",
    ),
}

_modelo = None


def verificar_hash(caminho, esperado):
    hash_atual = hashlib.sha256(caminho.read_bytes()).hexdigest()
    if hash_atual != esperado:
        raise ValueError(f"Arquivo alterado: {caminho.name}")


def carregar(versao="B"):
    versao = versao.upper()
    if versao not in HASHES:
        raise ValueError("Versão deve ser A, B ou C")

    corpus = ARQUIVOS / "02_Corpora" / f"corpus-{versao}.json"
    indice = ARQUIVOS / "04_Busca_Vetorial" / f"indice-{versao}.npy"

    verificar_hash(corpus, HASHES[versao][0])
    verificar_hash(indice, HASHES[versao][1])

    chunks = json.loads(corpus.read_text(encoding="utf-8"))["chunks"]
    vetores = np.load(indice, allow_pickle=False)

    if len(chunks) != 341 or vetores.shape != (341, 768):
        raise ValueError("Corpus e índice incompatíveis")

    return chunks, vetores


def buscar(pergunta, versao="B", top_k=5):
    global _modelo

    chunks, vetores = carregar(versao)

    if _modelo is None:
        _modelo = SentenceTransformer(MODELO, revision=REVISAO, device="cpu")

    consulta = _modelo.encode(
        ["query: " + pergunta],
        convert_to_numpy=True,
    ).astype(np.float32)[0]

    consulta /= max(float(np.linalg.norm(consulta)), 1e-12)

    scores = vetores @ consulta
    posicoes = np.argsort(-scores, kind="stable")[:top_k]

    from conhecimento import FONTES

    def dados_fonte(chunk):
        pdf = FONTES_MD_PDF[chunk["doc_path"]]
        return FONTES[pdf]

    return [
        {
            "funcao": dados_fonte(chunks[i])["funcao"],
            "limitacao": dados_fonte(chunks[i])["limitacao"],
            "id": chunks[i]["id"],
            "fonte": chunks[i]["doc_path"],
            "titulo": chunks[i]["doc_title"],
            "trecho": chunks[i]["text"],
            "score": float(scores[i]),
            "posicao": ordem,
        }
        for ordem, i in enumerate(posicoes, start=1)
    ]


if __name__ == "__main__":
    pergunta = (
        "Estou tão estressada com o trabalho que até quando "
        "chego em casa continuo pensando nos problemas. "
        "Tem alguma coisa que eu possa tentar?"
    )

    for item in buscar(pergunta):
        print(
            item["posicao"],
            item["id"],
            round(item["score"], 6),
            item["fonte"],
        )
