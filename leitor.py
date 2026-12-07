"""Consulta do fim de recebimento das propostas em editais textuais."""
import argparse
import json
import re
from datetime import date
from pathlib import Path
from pypdf import PdfReader

MES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
PROCESSO = re.compile(r"PROCESSO LICITATÓRIO\s*(?:N[º°.]*)?\s*(\d+/\d{4})", re.I)
PRAZO = re.compile(r"fim do recebimento das propostas eletrônicas.*?(\d{1,2})h\s*:?\s*(\d{2}).*?dia\s+(\d{1,2}) de (\w+) de (\d{4})", re.I)
BASE = Path(__file__).resolve().parent / "dados"

def consultar(arquivos):
    candidatos = []
    processos = set()
    for caminho in arquivos:
        leitor = PdfReader(caminho)
        paginas = [p.extract_text() or "" for p in leitor.pages]
        abertura = paginas[0] if paginas else ""
        identificacao = PROCESSO.search(abertura)
        if not identificacao:
            return {"estado": "revisar", "motivo": "Processo sem identificação"}
        processos.add(identificacao[1])
        retificado = "EDITAL RETIFICADO" in abertura.upper()
        if not retificado and "EDITAL DE LICITAÇÃO" not in abertura.upper():
            return {"estado": "revisar", "motivo": "Tipo de documento fora do escopo"}
        referencia = None
        prazos = []
        for pagina, texto in enumerate(paginas, 1):
            bloco = None
            for linha in texto.splitlines():
                linha = linha.strip()
                if referencia is None and "horário de brasília" in linha.lower() and "observarão" in linha.lower():
                    referencia = {"pagina": pagina, "trecho": linha}
                if re.match(r"onde se lê\s*:", linha, re.I):
                    bloco = "antigo"
                elif re.match(r"leia-se\s*:", linha, re.I):
                    bloco = "novo"
                m = PRAZO.search(linha)
                if m and (not retificado or bloco == "novo"):
                    hora, minuto, dia, mes, ano = m.groups()
                    try:
                        data = date(int(ano), MES.index(mes.lower()) + 1, int(dia))
                        if int(hora) > 23 or int(minuto) > 59:
                            raise ValueError
                    except ValueError:
                        return {"estado": "revisar", "motivo": "Data ou hora inválida"}
                    prazos.append({"data": data.isoformat(), "hora": f"{int(hora):02}:{minuto}",
                                   "arquivo": caminho.name, "pagina": pagina, "trecho": linha})
        candidatos.append((retificado, prazos, referencia))
    if len(processos) != 1:
        return {"estado": "revisar", "motivo": "Informe documentos de um único processo"}
    maior = max(item[0] for item in candidatos)
    atuais = [(p, r) for grau, p, r in candidatos if grau == maior]
    valores = {(p["data"], p["hora"]) for prazos, _ in atuais for p in prazos}
    if len(valores) != 1 or any(not prazos for prazos, _ in atuais):
        return {"estado": "revisar", "motivo": "Prazo ausente ou conflitante na versão aplicável"}
    prazos, referencia = atuais[0]
    return {"estado": "encontrado", "processo": next(iter(processos)), **prazos[0],
            "referencia_horaria": referencia}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdfs", nargs="*", type=Path, help="Edital original e/ou retificado")
    args = parser.parse_args()
    print(json.dumps(consultar(args.pdfs or sorted(BASE.glob("*.pdf"))), indent=2, ensure_ascii=False))
