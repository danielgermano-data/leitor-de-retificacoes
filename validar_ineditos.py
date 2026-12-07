"""Avaliação reproduzível dos pregões de órgãos externos, com gabaritos por rodada."""
import argparse
import json
from pathlib import Path

from leitor import consultar
from validar_corpus import obter

PASTA = Path(__file__).resolve().parent / "avaliacoes" / "orgaos-ineditos"

def ler(nome):
    return json.loads((PASTA / nome).read_text(encoding="utf-8"))

def carregar_casos():
    fontes = ler("amostra.json")
    referencias = ler("referencias-ab.json")
    for grupo, manifesto in [("D", "reserva-final.json"), ("E", "reserva-e.json"), ("F", "reserva-f.json")]:
        fontes[grupo] = ler(manifesto)
    for grupo in "CDEF":
        referencias[grupo] = ler(f"referencias-{grupo.lower()}.json")
    return fontes, referencias

def julgar(r, esperado, nome):
    if isinstance(esperado, dict):
        return "revisao_correta" if r["estado"] == "revisar" else "resposta_indevida"
    if r["estado"] == "revisar":
        return "revisao_desnecessaria"
    if (r["arquivo"] == nome + ".pdf" and [r["pregao"], r["data"], r["hora"], r["pagina"]] == esperado[:4]
            and r["trecho"].strip() and (len(esperado) == 4 or r.get("vinculo_com_sessao", {}).get("pagina") == esperado[4])):
        return "prazo_correto"
    return "resposta_incorreta"

def avaliar(cache, grupos, offline):
    fontes, gabaritos = carregar_casos()
    registros = []
    for grupo in grupos:
        for nome, esperado in gabaritos[grupo].items():
            arq = obter(nome, fontes[grupo][nome], cache / grupo, offline)
            resposta = consultar([arq])
            classe = julgar(resposta, esperado, nome)
            print(grupo, nome, classe, resposta.get("data", ""), resposta.get("hora", ""), flush=True)
            registros.append(dict(grupo=grupo, documento=nome, classe=classe, resposta=resposta))
    return registros

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, default=Path(".cache-editais") / "ineditos")
    cli.add_argument("--grupo", choices=list("ABCDEF"), action="append")
    cli.add_argument("--somente-cache", action="store_true")
    cli.add_argument("--saida", type=Path)
    args = cli.parse_args()
    try:
        registros = avaliar(args.cache, args.grupo or "ABCDEF", args.somente_cache)
    except (OSError, ValueError) as erro:
        cli.exit(2, f"Avaliação indisponível: {erro}\n")
    if args.saida:
        args.saida.write_text(json.dumps(registros, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    raise SystemExit(int(any(r["classe"] not in {"prazo_correto","revisao_correta"} for r in registros)))
