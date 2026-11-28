#!/usr/bin/env python3
"""Backlog da Amussis (GitHub Projects "Amussis" da organização amussislabs).

Ferramenta para pessoas e agentes criarem, consultarem e moverem cards. Só depende do `gh`
autenticado (escopos: repo, project) e da biblioteca padrão do Python.

Uso:
  backlog.py listar   [--status S] [--repo R] [--fase F] [--todos]
  backlog.py proxima  [--repo R]
  backlog.py ver      REPO#N
  backlog.py criar    --repo R --titulo T (--corpo T | --corpo-arquivo F)
                      [--status S] [--prioridade P] [--fase F] [--tipo T] [--estimativa N]
                      [--fechada]
  backlog.py mover    REPO#N STATUS
  backlog.py campos   REPO#N [--prioridade P] [--fase F] [--tipo T] [--estimativa N]

REPO pode ser curto ("enrichment-algorithm") ou completo ("amussislabs/enrichment-algorithm").
Valores aceitam prefixo, sem acento e sem diferenciar maiúsculas: "andamento", "p1", "f2", "rev".
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import unicodedata
from functools import lru_cache
from typing import Any

ORG = "amussislabs"
TITULO_PROJETO = "Amussis"
ORDEM_STATUS = ["Backlog", "Pronto", "Em andamento", "Em revisão", "Concluído"]


# ---------------------------------------------------------------- gh
def gh(*args: str, entrada: str | None = None) -> str:
    resultado = subprocess.run(
        ["gh", *args], capture_output=True, text=True, input=entrada, check=False
    )
    if resultado.returncode != 0:
        sys.exit(f"erro no gh {' '.join(args[:3])}: {resultado.stderr.strip()}")
    return resultado.stdout


def gh_json(*args: str) -> Any:
    return json.loads(gh(*args))


def _normalizar(texto: str) -> str:
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    )
    return sem_acento.lower().strip()


@lru_cache(maxsize=1)
def projeto() -> tuple[int, str]:
    projetos = gh_json("project", "list", "--owner", ORG, "--format", "json")["projects"]
    for p in projetos:
        if p["title"] == TITULO_PROJETO:
            return int(p["number"]), str(p["id"])
    sys.exit(f"projeto '{TITULO_PROJETO}' não encontrado em {ORG}")


@lru_cache(maxsize=1)
def campos() -> dict[str, dict[str, Any]]:
    numero, _ = projeto()
    lista = gh_json("project", "field-list", str(numero), "--owner", ORG, "--format", "json")
    return {c["name"]: c for c in lista["fields"]}


def _campo(nome_parcial: str) -> dict[str, Any]:
    for nome, campo in campos().items():
        if _normalizar(nome).startswith(_normalizar(nome_parcial)):
            return campo
    sys.exit(f"campo '{nome_parcial}' não existe no projeto")


def _opcao(campo: dict[str, Any], valor: str) -> dict[str, Any]:
    alvo = _normalizar(valor)
    for opcao in campo.get("options", []):
        if _normalizar(opcao["name"]).startswith(alvo) or alvo in _normalizar(opcao["name"]):
            return dict(opcao)
    validas = ", ".join(o["name"] for o in campo.get("options", []))
    sys.exit(f"valor '{valor}' inválido para {campo['name']} (opções: {validas})")


def _repo(repo: str) -> str:
    return repo if "/" in repo else f"{ORG}/{repo}"


def _ref(ref: str) -> tuple[str, int]:
    if "#" not in ref:
        sys.exit(f"referência inválida '{ref}': use REPO#NUMERO")
    repo, numero = ref.split("#", 1)
    return _repo(repo), int(numero)


# ---------------------------------------------------------------- itens
def itens() -> list[dict[str, Any]]:
    numero, _ = projeto()
    dados = gh_json(
        "project", "item-list", str(numero), "--owner", ORG, "--format", "json", "--limit", "1000"
    )
    resultado = []
    for item in dados["items"]:
        conteudo = item.get("content", {})
        normalizado = {_normalizar(k): v for k, v in item.items()}
        resultado.append({
            "id": item["id"],
            "repo": conteudo.get("repository", ""),
            "numero": conteudo.get("number"),
            "titulo": conteudo.get("title", item.get("title", "")),
            "url": conteudo.get("url", ""),
            "status": normalizado.get("status", ""),
            "prioridade": normalizado.get("prioridade", ""),
            "fase": normalizado.get("fase", ""),
            "tipo": normalizado.get("tipo", ""),
        })  # fmt: skip
    return resultado


def _id_item(repo: str, numero: int) -> str:
    projeto_numero, _ = projeto()
    url = f"https://github.com/{repo}/issues/{numero}"
    adicionado = gh_json(
        "project", "item-add", str(projeto_numero), "--owner", ORG, "--url", url, "--format", "json"
    )
    return str(adicionado["id"])


def _definir(id_item: str, nome_campo: str, valor: str) -> None:
    _, projeto_id = projeto()
    campo = _campo(nome_campo)
    args = ["project", "item-edit", "--id", id_item, "--project-id", projeto_id,
            "--field-id", campo["id"]]  # fmt: skip
    if campo.get("options"):
        args += ["--single-select-option-id", _opcao(campo, valor)["id"]]
    else:
        args += ["--number", str(float(valor))]
    gh(*args)


def _ordem_prioridade(item: dict[str, Any]) -> tuple[int, str, int]:
    prioridade = item["prioridade"] or "P9"
    return (int(prioridade[1]) if prioridade[1:2].isdigit() else 9, item["repo"], item["numero"] or 0)


def _imprimir(lista: list[dict[str, Any]]) -> None:
    if not lista:
        print("(nenhum item)")
        return
    for i in lista:
        ref = f"{i['repo'].split('/')[-1]}#{i['numero']}"
        print(f"{ref:<26} {i['status']:<13} {i['prioridade'][:2]:<3} {i['fase'][:2]:<3} {i['titulo']}")


# ---------------------------------------------------------------- comandos
def cmd_listar(a: argparse.Namespace) -> None:
    lista = itens()
    if a.status:
        status = _opcao(_campo("Status"), a.status)["name"]
        lista = [i for i in lista if i["status"] == status]
    elif not a.todos:
        lista = [i for i in lista if i["status"] != "Concluído"]
    if a.repo:
        lista = [i for i in lista if i["repo"] == _repo(a.repo)]
    if a.fase:
        lista = [i for i in lista if _normalizar(i["fase"]).startswith(_normalizar(a.fase))]
    lista.sort(key=lambda i: (ORDEM_STATUS.index(i["status"]) if i["status"] in ORDEM_STATUS
                              else 9, *_ordem_prioridade(i)))  # fmt: skip
    _imprimir(lista)


def cmd_proxima(a: argparse.Namespace) -> None:
    lista = [i for i in itens() if i["status"] == "Pronto"]
    if a.repo:
        lista = [i for i in lista if i["repo"] == _repo(a.repo)]
    if not lista:
        print("Nenhum item em 'Pronto'. Veja o Backlog: backlog.py listar --status backlog")
        return
    escolhido = sorted(lista, key=_ordem_prioridade)[0]
    _imprimir([escolhido])
    print(escolhido["url"])


def cmd_ver(a: argparse.Namespace) -> None:
    repo, numero = _ref(a.ref)
    dados = gh_json("issue", "view", str(numero), "-R", repo, "--json",
                    "title,state,body,labels,url,comments")  # fmt: skip
    item = next((i for i in itens() if i["repo"] == repo and i["numero"] == numero), None)
    print(f"{dados['title']}  [{dados['state']}]  {dados['url']}")
    if item:
        print(f"Status: {item['status']} | Prioridade: {item['prioridade']} | "
              f"Fase: {item['fase']} | Tipo: {item['tipo']}")  # fmt: skip
    print("\n" + (dados["body"] or "(sem descrição)"))


def cmd_criar(a: argparse.Namespace) -> None:
    corpo = a.corpo
    if a.corpo_arquivo:
        with open(a.corpo_arquivo, encoding="utf-8") as arquivo:
            corpo = arquivo.read()
    repo = _repo(a.repo)
    url = gh("issue", "create", "-R", repo, "--title", a.titulo, "--body", corpo or "").strip()
    numero = int(url.rstrip("/").split("/")[-1])
    id_item = _id_item(repo, numero)
    _definir(id_item, "Status", a.status)
    for nome, valor in (("Prioridade", a.prioridade), ("Fase", a.fase), ("Tipo", a.tipo),
                        ("Estimativa", a.estimativa)):  # fmt: skip
        if valor:
            _definir(id_item, nome, str(valor))
    if a.fechada:
        gh("issue", "close", str(numero), "-R", repo, "--reason", "completed")
    print(f"{repo.split('/')[-1]}#{numero} {url}")


def cmd_mover(a: argparse.Namespace) -> None:
    repo, numero = _ref(a.ref)
    status = _opcao(_campo("Status"), a.status)["name"]
    _definir(_id_item(repo, numero), "Status", status)
    print(f"{a.ref} → {status}")


def cmd_campos(a: argparse.Namespace) -> None:
    repo, numero = _ref(a.ref)
    id_item = _id_item(repo, numero)
    for nome, valor in (("Prioridade", a.prioridade), ("Fase", a.fase), ("Tipo", a.tipo),
                        ("Estimativa", a.estimativa)):  # fmt: skip
        if valor:
            _definir(id_item, nome, str(valor))
    print(f"{a.ref} atualizado")


def main() -> None:
    parser = argparse.ArgumentParser(description="Backlog da Amussis (GitHub Projects).")
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("listar")
    p.add_argument("--status")
    p.add_argument("--repo")
    p.add_argument("--fase")
    p.add_argument("--todos", action="store_true", help="inclui concluídos")
    p.set_defaults(func=cmd_listar)

    p = sub.add_parser("proxima")
    p.add_argument("--repo")
    p.set_defaults(func=cmd_proxima)

    p = sub.add_parser("ver")
    p.add_argument("ref")
    p.set_defaults(func=cmd_ver)

    p = sub.add_parser("criar")
    p.add_argument("--repo", required=True)
    p.add_argument("--titulo", required=True)
    p.add_argument("--corpo")
    p.add_argument("--corpo-arquivo")
    p.add_argument("--status", default="Backlog")
    p.add_argument("--prioridade")
    p.add_argument("--fase")
    p.add_argument("--tipo")
    p.add_argument("--estimativa", type=float)
    p.add_argument("--fechada", action="store_true", help="cria já concluída (histórico)")
    p.set_defaults(func=cmd_criar)

    p = sub.add_parser("mover")
    p.add_argument("ref")
    p.add_argument("status")
    p.set_defaults(func=cmd_mover)

    p = sub.add_parser("campos")
    p.add_argument("ref")
    p.add_argument("--prioridade")
    p.add_argument("--fase")
    p.add_argument("--tipo")
    p.add_argument("--estimativa", type=float)
    p.set_defaults(func=cmd_campos)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
