---
name: backlog
description: Backlog da Amussis no GitHub Projects ("Amussis", org amussislabs). Use para escolher a próxima tarefa, consultar, criar issues/cards e mover status (Backlog → Pronto → Em andamento → Em revisão → Concluído). Use sempre ao começar ou terminar uma tarefa, ou quando encontrar trabalho novo fora do escopo atual.
---

# Backlog da Amussis

O quadro **"Amussis"** (GitHub Projects da organização `amussislabs`) é a fonte da verdade do
status de todo o trabalho: código (`enrichment-algorithm`, `vetresponde`) e negócio (`gestao`).
Os docs de roadmap guardam estratégia e ordem das fases; o **status** vive no quadro.

Ferramenta: `python3 .claude/skills/backlog/backlog.py <comando>` (requer `gh` com escopos
`repo` e `project`). Valores aceitam prefixo e sem acento (`andamento`, `p1`, `f2`).

## Fluxo obrigatório de trabalho

1. **Escolher**: `backlog.py proxima --repo <repo>` (item em "Pronto" de maior prioridade).
   Se o usuário pediu uma tarefa específica, use-a. Leia com `backlog.py ver <repo>#N`.
2. **Começar**: `backlog.py mover <repo>#N andamento` e crie a branch
   `<id-curto>-<descricao>` (ex.: `f1-02-de-para-municipios`).
3. **Durante**: trabalho novo descoberto fora do escopo vira issue nova em Backlog
   (`backlog.py criar ...`), não é feito no mesmo PR.
4. **Terminar**: PR com `Closes #N` no corpo e checklist dos critérios de aceite;
   `backlog.py mover <repo>#N revisao`. O card vai para "Concluído" sozinho quando o PR é
   mergeado/issue fechada (workflow do Projects).
5. **Bloqueio**: comente na issue o motivo e volte para "Pronto" ou "Backlog".

Nunca mova para "Concluído" algo cujo critério de aceite não foi verificado.

## Comandos

```bash
B=".claude/skills/backlog/backlog.py"
python3 $B listar                                  # tudo que não está concluído
python3 $B listar --status pronto --repo enrichment-algorithm
python3 $B proxima --repo vetresponde
python3 $B ver enrichment-algorithm#12
python3 $B mover enrichment-algorithm#12 andamento
python3 $B campos gestao#3 --prioridade p1 --estimativa 0.5
python3 $B criar --repo enrichment-algorithm --titulo "[F1-02] De-para de municípios" \
  --corpo-arquivo /tmp/corpo.md --status backlog --prioridade p2 --fase f1 --tipo dados
```

## Como escrever uma issue

Título: `[ID] Descrição curta` quando houver ID de roadmap (ex.: `[F1-02] ...`).
Corpo (markdown):

```markdown
## Contexto
Por que existe e o que destrava.

## Docs a ler
- docs/...

## Depende de
- #N

## Critérios de aceite
- [ ] Critério verificável 1
- [ ] Critério verificável 2
```

Campos: **Prioridade** (P0 urgente … P3 baixa), **Fase** (F0–F4, Operação, Negócio),
**Tipo** (feature, bug, infra, dados, docs, negócio), **Estimativa (dias)**.
Tarefas de negócio sem código (contador, INPI, contratos, contas) vão no repo `gestao`.
