"""Identifica o prazo de recebimento de propostas em PDFs textuais de pregão."""
import argparse
import json
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from extracao import PREGAO, interpretar, simples

BASE = Path(__file__).resolve().parent / "dados"


def revisao(motivo):
    return {"estado": "revisar", "motivo": motivo}


def resolver(documentos):
    if not documentos:
        return revisao("Informe ao menos um documento")
    for doc in documentos:
        if doc.erro:
            return revisao(f"{doc.arquivo}: {doc.erro}")
    if len({d.pregao for d in documentos}) != 1:
        return revisao("Os documentos identificam pregões diferentes")
    processos = {d.processo for d in documentos if d.processo}
    cnpjs = {d.cnpj for d in documentos if d.cnpj}
    if len(processos) > 1 or len(cnpjs) > 1:
        return revisao("Processo ou órgão incompatível entre os documentos")

    if len(documentos) == 1:
        atual = documentos[0]
    else:
        revisoes = [d for d in documentos if d.retificado]
        if len(documentos) != 2 or len(revisoes) != 1:
            return revisao("Ordem de vigência não comprovada")
        atual = revisoes[0]
        origem = next(d for d in documentos if not d.retificado)
        mesmo_cnpj = origem.cnpj and origem.cnpj == atual.cnpj
        prazos_originais = {(p["data"], p["hora"]) for p in origem.prazos}
        mesmo_municipio = origem.municipio and origem.municipio == atual.municipio
        confirma_substituicao = bool(prazos_originais and prazos_originais == atual.anteriores)
        if origem.municipio and atual.municipio and not mesmo_municipio:
            return revisao("Os documentos mencionam municípios diferentes")
        if prazos_originais and atual.anteriores and not confirma_substituicao:
            return revisao("O prazo substituído diverge do edital fornecido")
        if not mesmo_cnpj and not (mesmo_municipio and confirma_substituicao):
            return revisao("Vínculo insuficiente entre o edital e a retificação")
    if len({(p["data"], p["hora"]) for p in atual.prazos}) != 1:
        return revisao("Prazo ausente ou conflitante na versão aplicável")
    return {"estado": "encontrado", "pregao": atual.pregao, "processo": next(iter(processos), None),
            **atual.prazos[0], "referencia_horaria": atual.fuso}


def consultar(arquivos):
    documentos = []
    for caminho in dict.fromkeys(map(Path, arquivos)):
        try:
            with caminho.open("rb") as arquivo:
                leitor = PdfReader(arquivo)
                if leitor.is_encrypted:
                    return revisao(f"{caminho.name}: PDF protegido")
                paginas = [p.extract_text() or "" for p in leitor.pages]
                # Alguns PDFs posicionam cada sílaba ou algarismo separadamente.
                if not PREGAO.search(simples(" ".join(paginas[:2]))):
                    for indice in range(min(2, len(paginas))):
                        if leitor.pages[indice].get_contents() is None:
                            continue
                        layout = leitor.pages[indice].extract_text(extraction_mode="layout")
                        if layout and layout.strip():
                            paginas[indice] = layout
        except (OSError, PyPdfError, ValueError) as erro:
            return revisao(f"{caminho.name}: leitura indisponível ({type(erro).__name__})")
        documentos.append(interpretar(paginas, caminho.name))
    return resolver(documentos)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pdfs", nargs="*", type=Path, help="Um documento ou um edital e sua retificação")
    cli.add_argument("--exigir-prazo", action="store_true", help="Retorna código 2 se a resposta exigir revisão")
    args = cli.parse_args()
    padrao = [BASE / "edital-original.pdf", BASE / "edital-retificado.pdf"]
    resposta = consultar(args.pdfs or padrao)
    print(json.dumps(resposta, indent=2, ensure_ascii=False))
    if args.exigir_prazo and resposta["estado"] == "revisar":
        raise SystemExit(2)
