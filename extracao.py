"""Extração de prazos com preservação do trecho e do número da página."""
from dataclasses import dataclass, field
from datetime import date, time
import re
import unicodedata


def simples(texto):
    letras = unicodedata.normalize("NFD", texto.casefold())
    return " ".join("".join(c for c in letras if not unicodedata.combining(c)).split())


MESES = "janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro".split()
NUMERO = r"\s*(?:n[.º°o]*\s*)?(\d[\d.]*)\s*/\s*(\d{2}\s?\d{2})(?!\d)"
PREGAO = re.compile(r"\bpregao (?:eletronico|na forma eletronica)" + NUMERO)
PROCESSO = re.compile(r"\bprocesso(?: licitatorio| administrativo| adm(?: 1doc)?)?" + NUMERO)
CNPJ = re.compile(r"\bcnpj(?:\s+sob\s+o)?\s*[:nº°. ]*\s*(\d{2}\.\d{3}\.\d{3}/\d{4}\s*-\s*\d{2})")
MUNICIPIO = re.compile(r"(?:prefeitura (?:municipal |do municipio )de|municipio de)\s+([a-z]+(?: (?:d[ao]s? |de )?[a-z]+){0,5}?)(?=\s*[,/.\n(]|$)")
ALVO = re.compile(
    r"^(?:(?:data (?:e hora )?)?(?:limite|fim|termino|encerramento|prazo(?: final)?)\s+"
    r"(?:(?:do|de|para o|para)\s+)?(?:recebimento|acolhimento|envio|entrega|apresentacao)\s+"
    r"(?:das?|de)\s+propostas?\b|data e hora final das? propostas?\b|"
    r"(?:recebimento|apresentacao) (?:das?|de) propostas?(?: eletronicas?)?\s*:?\s*"
    r"(?:(?:sera\s+)?ate\b|(?:\d{1,2}[^;\n:]{1,45}?\s+)?a partir\b[^;\n]{1,100}?\bate\b))"
)
DATA = re.compile(r"\b(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})\b|\b(\d{1,2}) de ([a-z]+) de (\d{4})\b")
HORA = re.compile(r"(?<![\d/:])(\d{1,2})\s*(?::\s*(\d{2})(?::00)?h?|h\s*:?\s*(\d{2})?(?:\s*m(?:in)?)?)(?![\da-z:])")
OUTRO_EVENTO = re.compile(r"\b(?:abertura|disputa|lances|sessao|inicio|onde se le|leia[\s-]se)\b")
MARCADOR = re.compile(r"^(onde se le|leia[\s-]se)\s*:?\s*")
CONTINUACAO = re.compile(r"^(?:\d|de (?:janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\b|ate\b|as\b|do dia\b|dia\b|horas?\b|brasilia\b|\(horario|\()")
FUSO = re.compile(r"horario (?:oficial )?de brasilia")
GERAL = re.compile(r"referencia de tempo|observar[a-z]*.{0,35}horario|todas as referencias")


def numero(regra, texto):
    m = regra.search(texto)
    return f"{int(m[1].replace('.', ''))}/{m[2].replace(' ', '')}" if m else None


def extrair_instante(texto):
    datas, horarios = list(DATA.finditer(texto)), list(HORA.finditer(texto))
    if len(datas) != 1 or len(horarios) != 1:
        return None
    d, h = datas[0], horarios[0]
    try:
        if d[1]:
            dia = date(int(d[3]), int(d[2]), int(d[1]))
        else:
            dia = date(int(d[6]), MESES.index(d[5]) + 1, int(d[4]))
        hora = time(int(h[1]), int(h[2] or h[3] or 0))
    except ValueError:
        return None
    return dia.isoformat(), hora.strftime("%H:%M")


VINCULO = re.compile(
    r"(?:cadastrar|encaminhar|enviar|apresentar)[^.;]{0,60}\bpropostas?\b"
    r"[^.;]{0,160}\bate (?:a )?data e (?:o )?horario (?:marcados?|estabelecidos?|fixados?|previstos?) "
    r"para (?:a )?abertura da sessao"
)


def prazo_na_sessao(paginas, doc):
    """Exige tanto o calendário de abertura quanto a cláusula de encerramento."""
    horarios = []
    limites_explicitos = set()
    regra = None
    for n, pagina in enumerate(paginas, 1):
        linhas = [l.strip() for l in pagina.splitlines() if l.strip()]
        for i, linha in enumerate(linhas):
            if "proposta" in simples(linha):
                segmento = simples(" ".join(linhas[i:i+3]))
                for limite in re.finditer(r"\bpropostas?\b.{0,100}?\bate\s+(?:as\s+)?(?=\d)", segmento):
                    hora = HORA.match(segmento, limite.end())
                    if hora:
                        limites_explicitos.add((int(hora[1]), int(hora[2] or hora[3] or 0)))
            if regra is None and re.search(r"\b(cadastrar|encaminhar|enviar|apresentar)\b", simples(linha)):
                clausula = " ".join(linhas[i:i + 3])
                if VINCULO.search(simples(clausula)):
                    regra = {"pagina": n, "trecho": clausula}
            if n > 2:
                continue
            rotulo = simples(linha)
            calendario = re.match(r"^(?:data (?:da|de) (?:abertura|sessao)|abertura da sessao)", rotulo)
            data_com_contexto = (rotulo.startswith("data:") and
                                 "abertura da sessao" in simples(" ".join(linhas[max(0, i-4):i])))
            if not calendario and not data_com_contexto:
                continue
            trecho = linha
            for extra in linhas[i+1:i+4]:
                if extrair_instante(simples(trecho)):
                    break
                if not re.match(r"^(?:dia\b|\d|data:|horario\b|as\b)", simples(extra)):
                    break
                trecho += " " + extra
            instante = extrair_instante(simples(trecho))
            if instante:
                horarios.append((instante, n, trecho))
    if regra and len({h[0] for h in horarios}) == 1:
        (dia, hora), n, trecho = horarios[0]
        if limites_explicitos and limites_explicitos != {tuple(map(int, hora.split(":")))}:
            doc.erro = "A cláusula de envio diverge do horário da sessão"
            return
        doc.prazos.append({"data": dia, "hora": hora, "arquivo": doc.arquivo,
                           "pagina": n, "trecho": trecho, "vinculo_com_sessao": regra})
        if FUSO.search(simples(trecho)):
            doc.fuso = {"pagina": n, "trecho": trecho}


@dataclass
class Documento:
    arquivo: str
    pregao: str | None
    processo: str | None
    cnpj: str | None
    municipio: str | None
    retificado: bool
    prazos: list = field(default_factory=list)
    anteriores: set = field(default_factory=set)
    fuso: dict | None = None
    erro: str | None = None


def interpretar(paginas, arquivo):
    cabecalho = simples(" ".join(paginas[:2]))
    abertura = simples(paginas[0])[:1800] if paginas else ""
    identificacao = "\n".join(simples(l) for p in paginas[:8] for l in p.splitlines())
    cnpj = CNPJ.search(identificacao)
    municipio = MUNICIPIO.search(identificacao)
    retificado = bool(re.search(r"\berrata\b|edital retificado|(?:aviso|edital) de retificacao", abertura[:900]))
    doc = Documento(arquivo, numero(PREGAO, cabecalho), numero(PROCESSO, cabecalho),
                    re.sub(r"\D", "", cnpj[1]) if cnpj else None,
                    municipio[1] if municipio else None, retificado)
    if len({(m[1], m[2]) for m in PREGAO.finditer(simples(paginas[0]) if paginas else "")}) > 1:
        doc.erro = "A primeira página identifica mais de um pregão"
        return doc
    if not doc.pregao or not abertura:
        doc.erro = "Texto ou identificação do pregão indisponível"
        return doc
    if re.search(r"(?:aviso de (?:suspensao|reabertura)|solicitacao de alteracao)", abertura[:900]):
        doc.erro = "Aviso ou solicitação exige reconstrução do histórico"
        return doc

    antigo = False
    for pagina, texto in enumerate(paginas, 1):
        linhas = [l.strip() for l in texto.splitlines() if l.strip()]
        for indice, linha in enumerate(linhas):
            bruto = simples(linha)
            marcador = MARCADOR.match(bruto)
            if marcador:
                antigo = marcador[1] == "onde se le"
                bruto = bruto[marcador.end():]
            if not antigo and not doc.fuso and FUSO.search(bruto) and GERAL.search(bruto):
                doc.fuso = {"pagina": pagina, "trecho": linha}
            conteudo = bruto.lstrip("•\uf0b7*- ")
            alvo = ALVO.match(conteudo)
            trecho = linha
            proxima = indice + 1
            if not alvo and proxima < len(linhas) and re.match(r"^propostas?\b", simples(linhas[proxima])):
                conteudo += " " + simples(linhas[proxima])
                alvo = ALVO.match(conteudo)
                trecho += " " + linhas[proxima]
                proxima += 1
            if not alvo:
                continue
            valor = conteudo[alvo.end():]
            # Um único rótulo pode atribuir o mesmo instante aos dois eventos.
            valor = re.sub(r"^\s+e (?:inicio|abertura) da sessao(?: publica)?\s*:", "", valor)
            for extra in linhas[proxima:proxima + 3]:
                parte = simples(extra)
                if not CONTINUACAO.match(parte) or OUTRO_EVENTO.search(parte) or ALVO.match(parte):
                    break
                if extrair_instante(valor) and not parte.startswith(("brasilia", "(horario")):
                    break
                valor += " " + parte
                trecho += " " + extra
            # Uma linha pode pôr o prazo e a abertura da sessão lado a lado.
            janela = OUTRO_EVENTO.split(valor, maxsplit=1)[0]
            instante = extrair_instante(janela)
            if antigo:
                if instante:
                    doc.anteriores.add(instante)
            elif instante:
                doc.prazos.append({"data": instante[0], "hora": instante[1],
                                   "arquivo": arquivo, "pagina": pagina, "trecho": trecho})
                if FUSO.search(janela):
                    doc.fuso = {"pagina": pagina, "trecho": trecho}
            elif DATA.search(janela) or HORA.search(janela):
                doc.erro = "Prazo incompleto, inválido ou ambíguo"
    if not doc.prazos and not doc.erro and not retificado and not antigo:
        prazo_na_sessao(paginas, doc)
    return doc
