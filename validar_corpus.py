"""Reproduz a avaliação em documentos municipais com SHA-256 fixado."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

from extracao import simples
from leitor import BASE, consultar

# Tuplas positivas fixam o pregão, a data, a hora, o arquivo, a página e o campo.
# None indica que emitir uma data seria um erro.
CASOS = [
    (["edital-original"], ("31/2025", "2025-09-12", "08:59", "edital-original", 1, "fim do recebimento")),
    (["edital-original", "edital-retificado"], ("31/2025", "2025-09-30", "08:59", "edital-retificado", 1, "fim do recebimento")),
    (["congonhas"], ("90027/2025", "2025-09-03", "08:00", "congonhas", 2, "término do recebimento")),
    (["congonhas-41"], ("90041/2025", "2025-11-19", "08:00", "congonhas-41", 2, "término do recebimento")),
    (["corumbatai"], ("25/2025", "2025-09-11", "08:59", "corumbatai", 1, "limite de acolhimento")),
    (["leme-edital"], ("61/2025", "2025-07-11", "08:00", "leme-edital", 1, "término do recebimento")),
    (["leme"], ("61/2025", "2025-07-22", "08:00", "leme", 1, "término do recebimento")),
    (["leme-edital", "leme"], ("61/2025", "2025-07-22", "08:00", "leme", 1, "término do recebimento")),
    (["leme", "leme-edital"], ("61/2025", "2025-07-22", "08:00", "leme", 1, "término do recebimento")),
    (["unai"], ("43/2025", "2025-07-24", "09:00", "unai", 1, "fim do recebimento")),
    (["leme-edital", "leme-outro"], None),
    (["edital-original", "aviso-suspensao"], None),
    (["aviso-reabertura"], None),
    (["congonhas", "corumbatai"], None),
]


def obter(nome, fonte, cache, offline):
    local = BASE / (nome + ".pdf")
    caminho = local if local.is_file() else cache / (nome + ".pdf")
    if caminho.exists():
        if sha256(caminho.read_bytes()).hexdigest() != fonte["sha256"]:
            raise ValueError(f"{nome}: SHA-256 diverge da amostra avaliada")
        return caminho
    if offline:
        raise FileNotFoundError(f"{nome}: PDF ausente no cache")
    cache.mkdir(parents=True, exist_ok=True)
    req = Request(fonte["url"], headers={"User-Agent": "leitor-de-retificacoes/2"})
    with urlopen(req, timeout=30) as resposta:
        dados = resposta.read()
    if sha256(dados).hexdigest() != fonte["sha256"]:
        raise ValueError(f"{nome}: o arquivo remoto difere da versão de referência")
    with NamedTemporaryFile(dir=cache, delete=False) as temp:
        temp.write(dados)
    Path(temp.name).replace(caminho)
    return caminho


def validar(cache, offline):
    fontes = json.loads((BASE / "fontes-validacao.json").read_text(encoding="utf-8"))
    arquivos = {nome: obter(nome, fonte, cache, offline) for nome, fonte in fontes.items()}
    acertos = 0
    for nomes, esperado in CASOS:
        r = consultar([arquivos[n] for n in nomes])
        if esperado is None:
            ok = r["estado"] == "revisar"
        else:
            pregao, data, hora, arquivo, pagina, campo = esperado
            ok = (r["estado"] == "encontrado" and
                  (r["pregao"], r["data"], r["hora"], r["arquivo"], r["pagina"]) ==
                  (pregao, data, hora, arquivo + ".pdf", pagina) and
                  simples(campo) in simples(r["trecho"]))
        prazo = " ".join(filter(None, (r.get("data", r["estado"]), r.get("hora"))))
        print("OK" if ok else "FALHOU", " + ".join(nomes), "=>", prazo)
        acertos += int(ok)
    print(f"{acertos}/{len(CASOS)} cenários aprovados")
    return acertos == len(CASOS)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, default=Path(".cache-editais"))
    cli.add_argument("--somente-cache", action="store_true", help="Usar apenas os arquivos já disponíveis")
    args = cli.parse_args()
    try:
        passou = validar(args.cache, args.somente_cache)
    except (OSError, ValueError) as erro:
        cli.exit(2, f"Avaliação indisponível: {erro}\n")
    raise SystemExit(0 if passou else 1)
