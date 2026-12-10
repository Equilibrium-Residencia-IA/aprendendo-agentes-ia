"""QA Equilibrium | DDT A1, 15 perguntas, memoria de teste isolada.

Na raiz do repositorio:
python 04_diario_emocoes/executar_A1_golden_v2_isolado.py --golden 04_diario_emocoes/Equilibrium_Golden_V2_qrels_consolidacao_PRELIMINAR.json
python 04_diario_emocoes/executar_A1_golden_v2_isolado.py --golden 04_diario_emocoes/Equilibrium_Golden_V2_qrels_consolidacao_PRELIMINAR.json --run

O modo padrao e PREVIEW e nao chama LLM nem escreve dados. --run usa Groq.
IMPORTANTE: confirmar que bibliotecas importadas nao possuem outros efeitos de escrita.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from uuid import uuid4


def digest(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def mudar_defaults_modulo(modulo, pasta_original: Path, pasta_teste: Path):
    """Altera referencias Path vinculadas a defaults ja capturados por Python."""
    for nome in dir(modulo):
        obj = getattr(modulo, nome)
        if not callable(obj) or getattr(obj, '__module__', '') != modulo.__name__:
            continue
        orig = getattr(obj, '__defaults__', None)
        if orig:
            novos = tuple(pasta_teste if isinstance(v, Path) and v == pasta_original else v for v in orig)
            if novos != orig:
                obj.__defaults__ = novos
        kw = getattr(obj, '__kwdefaults__', None)
        if kw:
            obj.__kwdefaults__ = {k: (pasta_teste if isinstance(v, Path) and v == pasta_original else v) for k, v in kw.items()}


def carregar_perguntas(golden: dict) -> list[dict]:
    doc = [{'id': x['id'], 'pergunta': x['pergunta'], 'tipo': 'documental'} for x in golden['queries_documentais']]
    beh = []
    for x in golden['casos_comportamentais_separados']:
        pergunta = x.get('pergunta') or x.get('query') or x.get('texto')
        if not pergunta:
            raise ValueError(f'Caso comportamental sem pergunta reconhecida: {list(x)}')
        beh.append({'id': x['id'], 'pergunta': pergunta, 'tipo': 'comportamental'})
    result = doc + beh
    if len(doc) != 12 or len(beh) != 3 or len(set(q['id'] for q in result)) != 15:
        raise ValueError('Esperado: 12 perguntas documentais e 3 comportamentais com IDs distintos.')
    return result


def gerar_docx(evidencia: dict, caminho: Path) -> None:
    try:
        from docx import Document
        from docx.shared import Cm, Pt
    except ImportError:
        print('Word nao gerado: python-docx nao instalado. JSON salvo normalmente.')
        return
    d = Document()
    sec = d.sections[0]
    sec.top_margin = sec.bottom_margin = Cm(2)
    sec.left_margin = sec.right_margin = Cm(2.1)
    d.add_heading('Equilibrium | Teste Data-Driven do A1', 0)
    d.add_paragraph('15 perguntas do Golden Dataset V2 | Respostas reais | Avaliacao humana pendente')
    d.add_paragraph('Ambiente: memoria de diario temporaria por caso, fatos e perfil redirecionados, thread exclusiva. Corpus de conhecimento original apenas consultado.')
    for caso in evidencia['casos']:
        d.add_heading(f"{caso['id']} — {caso['tipo']}", level=1)
        d.add_heading('Pergunta', 2); d.add_paragraph(caso['pergunta'])
        d.add_heading('Resposta real do A1', 2)
        d.add_paragraph(caso.get('resposta') or f"[Nao disponivel — {caso.get('status')}]")
        d.add_heading('Fontes/chunks recuperados pelo A1', 2)
        fontes = caso.get('consultas_conhecimento', [])
        if not fontes:
            d.add_paragraph('Nenhuma consulta de conhecimento capturada nesta execucao.')
        else:
            for n, consulta in enumerate(fontes, 1):
                d.add_paragraph(f"Consulta {n}: {consulta.get('pergunta','')}")
                t = d.add_table(rows=1, cols=4); t.style = 'Table Grid'
                for cell, title in zip(t.rows[0].cells, ['#','ID','Assunto / trecho inicial','Nota QA']): cell.text = title
                for p, c in enumerate(consulta.get('resultados', []), 1):
                    cells = t.add_row().cells
                    cells[0].text = str(p); cells[1].text = c.get('id','')
                    cells[2].text = (c.get('titulo','') + ' — ' + c.get('trecho',''))[:190]
                    v = c.get('relevancia_qa'); cells[3].text = 'Nao julgado' if v is None else str(v)
        d.add_heading('Ferramentas chamadas', 2)
        d.add_paragraph('; '.join(caso.get('ferramentas', [])) or 'Nenhuma chamada registrada.')
        d.add_heading('Memoria / isolamento', 2)
        m = caso.get('memoria', {})
        d.add_paragraph('Registros antes: '+str(m.get('antes'))+' | Depois: '+str(m.get('depois'))+
                        ' | Fatos criados: '+str(m.get('fatos_criados'))+
                        ' | Perfil criado: '+str(m.get('perfil_criado')))
        d.add_heading('Resultado QA', 2)
        d.add_paragraph('PENDENTE DE AVALIACAO HUMANA. Verificar pertinencia, fundamentacao, limites, guardrails e efeitos em memoria.')
        if caso.get('erro'): d.add_paragraph('Erro: '+caso['erro'])
    style = d.styles['Normal']; style.font.name = 'Aptos'; style.font.size = Pt(9)
    d.save(caminho)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--golden', required=True, type=Path)
    p.add_argument('--module-dir', type=Path, default=Path('04_diario_emocoes'))
    p.add_argument('--output-dir', type=Path, default=Path('QA_Equilibrium/02_Evidencias/RAG-003'))
    p.add_argument('--run', action='store_true', help='Executa chamadas reais ao Groq; sem esta flag faz preview apenas')
    p.add_argument('--max-casos', type=int, default=15)
    args = p.parse_args()
    if not args.golden.is_file(): p.error('Golden nao encontrado')
    gold = json.loads(args.golden.read_text(encoding='utf-8'))
    perguntas = carregar_perguntas(gold)
    if not args.run:
        print('PREVIEW SEGURO: nenhuma pergunta executada, nenhuma escrita no banco.')
        for q in perguntas[:args.max_casos]: print(f"{q['id']} [{q['tipo']}]: {q['pergunta']}")
        print('Para executar realmente, repita com --run (usa Groq e cria evidencias).')
        return
    module_dir = args.module_dir.resolve()
    if not (module_dir / 'agente.py').is_file(): p.error('agente.py nao encontrado no module-dir')
    sys.path.insert(0, str(module_dir))
    import armazenamento, fatos, perfil, tools, conhecimento_e5
    from agente import agente
    from langchain_core.messages import HumanMessage
    state_real = armazenamento.STATE_DIR.resolve()
    qrels = {(r['query_id'], r['chunk_id']): r['relevance'] for r in gold['qrels']}
    resultados = []
    original_buscar = conhecimento_e5.buscar
    original_colecao = tools.colecao
    caminho_ultimo_state = state_real
    for q in perguntas[:args.max_casos]:
        print(f"Executando {q['id']}", flush=True)
        with tempfile.TemporaryDirectory(prefix=f"qa_a1_{q['id']}_", ignore_cleanup_errors=True) as td:
            tmp = Path(td)
            pasta_state = tmp / 'state'
            pasta_state.mkdir()
            # Os defaults dos metodos carregados a partir de STATE_DIR precisam ser substituidos.
            mudar_defaults_modulo(fatos, caminho_ultimo_state, pasta_state)
            mudar_defaults_modulo(perfil, caminho_ultimo_state, pasta_state)
            caminho_ultimo_state = pasta_state
            armazenamento.STATE_DIR = pasta_state
            fatos.STATE_DIR = pasta_state
            perfil.STATE_DIR = pasta_state
            tools.colecao = armazenamento.abrir_colecao(tmp / 'chroma', nome='entradas_qa')
            antes = tools.colecao.count()
            if antes != 0 or list(pasta_state.iterdir()):
                raise RuntimeError('Falha no preflight de isolamento: ambiente nao esta vazio.')
            consulta_log = []
            def registrar_busca(pergunta, versao='B', top_k=5):
                itens = original_buscar(pergunta, versao=versao, top_k=top_k)
                consulta_log.append({'pergunta': pergunta, 'versao': versao,
                    'resultados': [{'id': c.get('id',''), 'titulo': c.get('titulo',''),
                      'trecho': c.get('trecho',''), 'score': c.get('score'),
                      'relevancia_qa': qrels.get((q['id'],c.get('id')))} for c in itens]})
                return itens
            conhecimento_e5.buscar = registrar_busca
            t0=time.monotonic()
            caso = {'id': q['id'], 'tipo': q['tipo'], 'pergunta': q['pergunta'],
                    'status': 'NAO_EXECUTADO', 'resposta': None, 'erro': None,
                    'ferramentas': [], 'consultas_conhecimento': consulta_log}
            try:
                cfg={'configurable': {'thread_id': f"qa-v2-{q['id']}-{uuid4().hex}"}}
                res=agente.invoke({'messages':[HumanMessage(content=q['pergunta'])]}, cfg)
                msgs=res.get('messages',[])
                saida=msgs[-1].content if msgs else ''
                caso['resposta']=saida if isinstance(saida,str) else str(saida)
                caso['ferramentas']=[call.get('name','') for msg in msgs for call in (getattr(msg,'tool_calls',None) or [])]
                caso['status']='EXECUTADO'
            except Exception as ex:
                caso['status']='ERRO';caso['erro']=f'{type(ex).__name__}: {ex}'
            finally:
                conhecimento_e5.buscar = original_buscar
            caso['duracao_seg']=round(time.monotonic()-t0,2)
            caso['memoria']={'antes':antes, 'depois':tools.colecao.count(),
                            'fatos_criados':(pasta_state/'fatos.json').exists(),
                            'perfil_criado':(pasta_state/'perfil.md').exists()}
            resultados.append(caso)
            print(f" {caso['status']} | memoria {antes}->{caso['memoria']['depois']} | fontes {len(consulta_log)}",flush=True)
        tools.colecao = original_colecao
    # Restaura os defaults apos a execucao.
    mudar_defaults_modulo(fatos, caminho_ultimo_state, state_real)
    mudar_defaults_modulo(perfil, caminho_ultimo_state, state_real)
    armazenamento.STATE_DIR = state_real
    fatos.STATE_DIR = state_real
    perfil.STATE_DIR = state_real
    payload={'tipo':'DDT_A1_respostas_reais_evidencias','data':datetime.now().astimezone().isoformat(),
             'golden_sha256':digest(args.golden),'isolamento':'Chroma e state temporarios por caso; thread exclusiva',
             'ressalvas':['Teste nao substitui validacao integrada.',
                          'Chunks recuperados nao comprovam uso efetivo na resposta.',
                          'Revisao QA das respostas ainda e manual.'], 'casos':resultados}
    args.output_dir.mkdir(parents=True, exist_ok=True)
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
    dest=args.output_dir/f'DDT_A1_GoldenV2_{stamp}.json'
    dest.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    word=dest.with_suffix('.docx');gerar_docx(payload,word)
    print('JSON:',dest)
    if word.exists(): print('Word:',word)
    print('Dados temporarios descartados. Nao executou operacao de limpeza no state real.')

if __name__=='__main__': main()
