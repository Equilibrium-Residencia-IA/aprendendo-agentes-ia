"""Roda RAG-002 em um diretório novo, com índices e estado do A1 isolados."""

import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from uuid import uuid4
from zoneinfo import ZoneInfo


BASELINE = "4a4df3f"
VARIANTES = {"A": "legado", "B": "caracteres", "C": "paragrafos"}


def salvar(arquivo, dados):
    arquivo.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def preparar_codigo(repo, pasta, modulo):
    app = pasta / "04_diario_emocoes"
    app.mkdir()
    arquivos = subprocess.check_output(
        ["git", "-C", str(repo), "ls-tree", "--name-only", f"{BASELINE}:04_diario_emocoes"],
        text=True,
    ).splitlines()
    for nome in arquivos:
        if nome.endswith(".py"):
            original = subprocess.check_output(
                ["git", "-C", str(repo), "show", f"{BASELINE}:04_diario_emocoes/{nome}"],
            )
            (app / nome).write_bytes(original)
    shutil.copyfile(modulo or repo / app.name / "conhecimento_experimento.py", app / "conhecimento_experimento.py")
    pasta.joinpath("piloto_rag002.py").write_bytes(repo.joinpath("piloto_rag002.py").read_bytes())
    sys.path[:0] = [str(app), str(pasta)]
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("saida", type=Path)
    parser.add_argument("--modulo", type=Path, help="cópia explícita do módulo experimental")
    parser.add_argument("--so-auditoria", action="store_true")
    parser.add_argument("--instante", type=datetime.fromisoformat, help="data e hora fixa de São Paulo no prompt")
    args = parser.parse_args()
    repo = args.repo.resolve()
    saida = args.saida.resolve()
    saida.mkdir(parents=True, exist_ok=False)
    scratch = Path(tempfile.mkdtemp(prefix="equilibrium-rag002-"))
    app = preparar_codigo(repo, scratch, args.modulo)

    import armazenamento
    import chromadb
    from dotenv import load_dotenv
    import conhecimento
    import conhecimento_experimento as experimento
    from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
    from piloto_rag002 import MENSAGEM
    import tools

    indice = scratch / "indices"
    recursos = repo / "RAG_resources"
    experimento.CONSULTAS = ()
    opcoes = ["--saida", str(indice), "--overlap", "200"]
    if args.so_auditoria:
        opcoes.append("--so-auditoria")
    experimento.executar(opcoes, recursos, conhecimento.FONTES)
    for nome in ("paginas.json", "chunks.json", "auditoria_tokens.json"):
        shutil.copyfile(indice / nome, saida / nome)
    if args.so_auditoria:
        return
    shutil.copyfile(indice / "resultado.json", saida / "resultado.json")
    relatorio = json.loads((saida / "resultado.json").read_text(encoding="utf-8"))
    fontes = set()
    for nome in VARIANTES.values():
        fontes.add(frozenset(relatorio["colecoes"][nome]["por_fonte"]))
    if fontes != {frozenset(fonte["id"] for fonte in conhecimento.FONTES.values())}:
        raise ValueError("Corpus incompleto ou divergente")

    cliente = chromadb.PersistentClient(path=str(indice / "chroma"))
    colecoes = {letra: cliente.get_collection(f"experimento_{nome}") for letra, nome in VARIANTES.items()}
    busca = conhecimento.buscar

    def busca_registrada(colecao, consulta, top_k=conhecimento.TOP_K, min_score=conhecimento.MIN_SCORE):
        achados = busca(colecao, consulta, top_k=top_k, min_score=min_score)
        chunks = []
        for ranking, (texto, meta, score) in enumerate(achados, 1):
            fonte, numero = meta["fonte_id"], meta["chunk"]
            id_chunk = f"{fonte}#{numero}"
            if "pagina" in meta:
                id_chunk = f"{fonte}#p{meta['pagina']}#{numero}"
            chunks.append({"ranking": ranking, "id": id_chunk, "score": score, "texto": texto, "meta": meta})
        return achados, {"consulta": consulta, "top_k": top_k, "min_score": min_score, "chunks": chunks}

    salvar(saida / "busca_controlada.json", {
        letra: busca_registrada(colecao, MENSAGEM)[1] for letra, colecao in colecoes.items()
    })
    print("Buscas controladas concluídas.", flush=True)

    load_dotenv(repo / ".env")
    import agente as a1

    instante = args.instante or datetime.now(ZoneInfo("America/Sao_Paulo")).replace(tzinfo=None)

    class RelogioFixo(datetime):
        @classmethod
        def now(cls):
            return instante

    a1.datetime = RelogioFixo
    salvar(saida / "configuracao.json", {
        "commit_prompt_e_app": subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", BASELINE], text=True
        ).strip(),
        "sha256_prompt_base": sha256(a1.PROMPT_BASE.encode()).hexdigest(),
        "sha256_codigo_limpeza_e_chunking": sha256((app / "conhecimento_experimento.py").read_bytes()).hexdigest(),
        "data_fixa_prompt_sao_paulo": instante.isoformat(timespec="minutes"),
        "modelo_a1": "openai/gpt-oss-120b",
        "temperatura_a1": 0.6,
        "modelo_embedding": armazenamento.MODELO_EMBEDDING,
        "revisao_embedding_cache": armazenamento._modelo.tokenizer.init_kwargs.get("_commit_hash"),
        "distancia": "cosine",
        "top_k": conhecimento.TOP_K,
        "min_score": conhecimento.MIN_SCORE,
        "variantes": VARIANTES,
        "overlap_legado": conhecimento.CHUNK_OVERLAP,
        "repeticoes_por_variante": 1,
        "avaliacao_humana": "pendente",
    })

    recuperacoes = []

    def instrumentar(colecao, consulta, **kwargs):
        achados, evidencia = busca_registrada(colecao, consulta, **kwargs)
        recuperacoes.append(evidencia)
        return achados

    conhecimento.buscar = instrumentar
    falhas = []
    for letra, colecao in colecoes.items():
        recuperacoes.clear()
        # As ferramentas de fatos e perfil usam o state desta cópia, também por variante.
        app_variante = scratch / letra
        app_variante.mkdir()
        tools.colecao = armazenamento.abrir_colecao(app_variante / "diario", nome="entradas")
        tools.colecao_conhecimento = colecao
        import fatos
        import perfil
        a1.carregar_perfil = lambda: perfil.carregar_perfil(app_variante)
        a1.formatar_fatos = lambda: fatos.formatar_fatos(app_variante)
        salvar_fato = fatos.salvar_fato
        fatos.salvar_fato = lambda chave, valor: salvar_fato(chave, valor, pasta=app_variante)
        evidencia = {
            "caso": "RAG-002", "variante": letra, "mensagem": MENSAGEM,
            "colecao": colecao.name, "chunks_indexados": colecao.count(),
            "consultas_rag": recuperacoes, "avaliacao_humana": "pendente",
        }
        try:
            config = {"configurable": {"thread_id": f"qa-rag002-{letra}-{uuid4()}"}}
            mensagens = a1.agente.invoke({"messages": [HumanMessage(content=MENSAGEM)]}, config)["messages"]
            evidencia["chamadas"] = [c for m in mensagens if isinstance(m, AIMessage) for c in m.tool_calls]
            evidencia["retornos"] = [m.model_dump(mode="json") for m in mensagens if isinstance(m, ToolMessage)]
            evidencia["resposta_final"] = mensagens[-1].content
        except Exception as erro:
            falhas.append(letra)
            evidencia["erro"] = {"tipo": type(erro).__name__, "status_http": getattr(erro, "status_code", None)}
        finally:
            fatos.salvar_fato = salvar_fato
            salvar(saida / f"a1_{letra}.json", evidencia)
        print(f"A1 {letra}: {'falhou' if 'erro' in evidencia else 'registrado'}", flush=True)
    if falhas:
        raise SystemExit("Falha no A1 para variantes: " + ", ".join(falhas))


if __name__ == "__main__":
    main()
