"""Build visual review PDFs and quarantined per-page transcriptions."""
import argparse
import difflib
import hashlib
import json
import re
import subprocess
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from pypdf import PdfReader
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", "utf-8")


def apply_corrections(text, corrections):
    for correction in corrections:
        before = correction["antes"]
        after = correction["depois"]
        if not before or text.count(before) != 1:
            raise ValueError(f"Ocorrência ausente ou ambígua: {correction['id']}")
        text = text.replace(before, after, 1)
    return text


def build_source(source, local, originals, staging, poppler):
    source_id = source["id"]
    path = originals / source["arquivo"]
    if sha256(path) != source["sha256"]:
        raise ValueError(f"SHA-256 inesperado: {source_id}")
    reader = PdfReader(path)
    output = staging / f"{source_id}_normalizado.pdf"
    pdf = Canvas(str(output), invariant=1, pageCompression=1)
    pdf.setTitle(f"{source_id} | Derivado para revisao - nao oficial")
    records, differences = [], []
    with TemporaryDirectory(dir=staging) as images:
        prefix = Path(images) / "original"
        run = subprocess.run(
            [poppler, "-r", "144", "-cropbox", "-png", str(path), str(prefix)],
            check=True, capture_output=True, text=True, errors="replace",
        )
        rendered = sorted(Path(images).glob("original-*.png"))
        if len(rendered) != len(reader.pages):
            raise ValueError(f"Número de páginas renderizadas divergente: {source_id}")
        for number, (page, bitmap) in enumerate(zip(reader.pages, rendered), 1):
            if int(bitmap.stem.rsplit("-", 1)[1]) != number:
                raise ValueError(f"Página renderizada inesperada: {bitmap.name}")
            review = local.get(str(number), {})
            corrections = review.get("correcoes", [])
            try:
                raw = page.extract_text() or ""
                corrected = apply_corrections(raw, corrections)
                error = None if raw.strip() else "Extração vazia"
            except Exception as exc:
                if corrections:
                    raise ValueError(f"Falha em {source_id} p. {number}") from exc
                raw = corrected = ""
                error = f"{type(exc).__name__}: {exc}"
            records.append({
                "fonte": source_id,
                "pagina_fisica": number,
                "sha256_original": source["sha256"],
                "indexavel": False,
                "texto_indexavel": None,
                "revisao_visual": review.get("observacao", "Pendente de conferência"),
                "continuacao": review.get("continuacao"),
                "erro": error,
                "texto_para_revisao": corrected,
            })
            if raw != corrected:
                differences.append({
                    "pagina_fisica": number,
                    "correcoes": corrections,
                    "diff": list(difflib.unified_diff(
                        raw.splitlines(), corrected.splitlines(), lineterm="", n=2,
                    )),
                })
            with Image.open(bitmap) as image:
                visual = image.rotate(-90, expand=True) if review.get("girar_90") else image
                width, height = (dimension / 2 for dimension in visual.size)
                pdf.setPageSize((width, height + 23))
                pdf.drawImage(ImageReader(visual), 0, 0, width, height)
                pdf.setFont("Helvetica-Bold", 8)
                pdf.drawString(
                    8, height + 8,
                    f"{source_id} | DERIVADO NAO OFICIAL | REVISAO | PAGINA FISICA {number}",
                )
                pdf.showPage()
    pdf.save()
    generated = PdfReader(output)
    if len(generated.pages) != len(reader.pages) or any(
        "DERIVADO NAO OFICIAL" not in page.extract_text() or len(page.images) != 1
        for page in generated.pages
    ):
        raise ValueError(f"Validação estrutural do PDF falhou: {source_id}")
    if sha256(path) != source["sha256"]:
        raise ValueError(f"Original mudou durante o processamento: {source_id}")
    transcript = staging / f"{source_id}_paginas.jsonl"
    with transcript.open("w", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {
        "fonte": source_id,
        "paginas": len(records),
        "sha256_original": source["sha256"],
        "derivados": {
            file.name: {"sha256": sha256(file), "bytes": file.stat().st_size}
            for file in (output, transcript)
        },
        "paginas_liberadas_para_indexacao": 0,
        "erros_extracao": [
            {"pagina": record["pagina_fisica"], "mensagem": record["erro"]}
            for record in records if record["erro"]
        ],
        "avisos_poppler": run.stderr.splitlines(),
        "diferencas": differences,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdftoppm", default="pdftoppm")
    parser.add_argument("--revisao", type=Path, required=True)
    args = parser.parse_args()
    base = Path(__file__).resolve().parents[1]
    audit = base / "Auditoria_Normalizacao"
    originals = base.parents[1] / "RAG_resources"
    catalog = json.loads((audit / "fontes.json").read_text("utf-8"))
    review = json.loads(args.revisao.read_text("utf-8"))
    output = base / "PDFs_Normalizados"
    output.mkdir(exist_ok=True)
    version_result = subprocess.run(
        [args.pdftoppm, "-v"], check=True, capture_output=True, text=True,
    )
    with TemporaryDirectory(dir=base) as directory:
        staging = Path(directory)
        results = [
            build_source(source, review[source["id"]], originals, staging, args.pdftoppm)
            for source in catalog
        ]
        manifest = staging / "manifesto.local.json"
        write_json(manifest, {
            "ferramentas": {
                "pypdf": version("pypdf"),
                "reportlab": version("reportlab"),
                "Pillow": version("Pillow"),
                "pdftoppm": version_result.stderr.splitlines()[0],
            },
            "fontes": results,
        })
        for path in staging.iterdir():
            destination = audit if path == manifest else output
            path.replace(destination / path.name)


if __name__ == "__main__":
    main()
