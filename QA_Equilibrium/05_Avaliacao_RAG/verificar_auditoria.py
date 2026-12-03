"""Confere o contrato da auditoria e a preservação do corpus do RAG-002."""

import argparse
import json
from pathlib import Path


def ler(pasta, nome):
    return json.loads((pasta / nome).read_text(encoding="utf-8"))


def verificar(piloto, rodada):
    auditoria = ler(rodada, "auditoria_tokens.json")
    originais = ler(piloto, "chunks.json")
    novos = ler(rodada, "chunks.json")
    paginas = ler(rodada, "paginas.json")
    assert paginas == ler(piloto, "paginas.json"), "Extração ou limpeza divergente"
    janela = auditoria["max_seq_length"]
    for nome, dados in auditoria["variantes"].items():
        assert dados["antes"]["total"] == len(originais[nome])
        assert [r["id"] for r in dados["antes"]["por_chunk"]] == [r["id"] for r in originais[nome]]
        atual = dados["depois"]
        assert atual["truncados"] == atual["acima_limite"] == 0, nome
        assert atual["total"] == len(novos[nome])
        for registro, linha in zip(novos[nome], atual["por_chunk"], strict=True):
            assert linha["id"] == registro["id"]
            assert not linha["truncado"], linha["id"]
            assert linha["texto_tokens"] + linha["especiais"] == linha["total_tokens"]
            assert linha["total_tokens"] == linha["encoder_tokens"] <= janela, linha["id"]

    legado = {(r["meta"]["fonte_id"], r["meta"]["chunk"]): r["texto"] for r in originais["legado"]}
    for nome in novos:
        por_origem = {}
        if nome == "legado":
            textos = legado
        else:
            textos = {(p["fonte_id"], p["pagina"]): p["normalizado"] for p in paginas if "pagina" in p}
        for r in novos[nome]:
            meta = r["meta"]
            chave = meta["fonte_id"], meta.get("pagina", meta.get("chunk_original"))
            por_origem.setdefault(chave, []).append(r)
        for chave, texto in textos.items():
            coberto = 0
            for r in por_origem.get(chave, []):
                inicio, fim = r["meta"]["inicio"], r["meta"]["fim"]
                assert r["texto"] == texto[inicio:fim], r["id"]
                assert not texto[coberto:inicio].strip() and fim > coberto, r["id"]
                if nome != "caracteres":
                    assert inicio >= coberto, r["id"]
                coberto = fim
            assert not texto[coberto:].strip(), chave


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("piloto", type=Path)
    parser.add_argument("rodada", type=Path)
    args = parser.parse_args()
    verificar(args.piloto, args.rodada)
    print("A, B e C: zero chunks truncados e cobertura verificada.")
