# sync-from-timeline — importar o acervo do lawfare-timeline

Este documento descreve como os eventos do **lawfare-timeline** (Jekyll) chegam ao **lawfare.site** (Astro). O programa que faz a importação é o [`sync-from-timeline.py`](sync-from-timeline.py).

## Fluxo

```
lawfare-timeline/_posts/*.md
        │  extrair_posts_para_json.py  (via scripts de merge)
        │  usa lawfare_post_parser.py
        ▼
lawfare-timeline/_data/lawfare.json      ← dono dos ids
        │  reparar_descricao_fontes.py --apply   (só se houver dados antigos)
        ▼
lawfare.site/scripts/sync-from-timeline.py
        ▼
src/data/assuntos.json + data/*.json + lawfare-full.json + src/data/id-changes.json
+ src/data/METHODOLOGY.md  (definições de G, D, P e ev-* para /qualificadores)
        │  pnpm run build  (audit-json.mjs antes do astro build)
        ▼
dist/
```

## Passo a passo

1. **No timeline:** inclua os posts novos em `_data/lawfare.json` com o script de merge que você usa. Esses scripts carregam `parse_front_matter` de `extrair_posts_para_json.py`, que por sua vez usa o parser compartilhado `scripts/lawfare_post_parser.py`.
2. **No timeline, só se houver dados antigos:** repare descrições e fontes estragadas.
   ```bash
   python scripts/reparar_descricao_fontes.py
   ```
   O comando acima apenas simula e mostra contagens. Para gravar, rode de novo com `--apply`.
3. **No site, simulação:**
   ```bash
   python scripts/sync-from-timeline.py --dry-run
   ```
   Leia o relatório. Os campos `mantidas`, `adicionadas`, `substituidas` e `movidas` contam fichas, `orfas_mantidas` lista ids e `reparadas_do_timeline` traz contagens por campo. Linhas `ERRO` aparecem antes do relatório e linhas `#antigo -> #novo` aparecem logo depois delas.
4. **No site, gravação:**
   ```bash
   python scripts/sync-from-timeline.py
   ```
5. **No site, verificação:**
   ```bash
   pnpm run audit
   ```
   Depois, rode `pnpm run build`. Para pular as imagens OG, defina `LAWFARE_SKIP_OG=1`.
6. Revise o diff e faça o commit.

O caminho do timeline é, por padrão, a pasta irmã `../lawfare-timeline`. Para usar outro lugar, defina `LAWFARE_TIMELINE=D:/outro/caminho`.

## Regras do sync

O timeline é o dono dos ids **e do conteúdo** (desde dez/2026). Para cada id do timeline, a ficha do site passa a ser a do timeline, com todos os campos: título, data, categoria, tags (padrões P, dimensões D, gravidade G, `sem-padrao`), descrição, fontes, pessoas e instituições. Assim as correções das auditorias do timeline chegam ao site.

Duas exceções:

- **Descrição:** se a do timeline estiver vazia ou estragada (`>`, `|`, `>-`, `|-`) e a do site estiver boa, fica a do site.
- **Tags locais:** as tags de [`src/data/tags-locais.json`](../src/data/tags-locais.json) são acrescentadas às fichas listadas ali. Hoje só `usaid` em 4 estudos. Prefira levar a tag ao timeline.

Fichas do site que não estão no timeline:

| Situação | O que acontece |
|---|---|
| Duplicata marcada no timeline (`meta.duplicata_de`) | Sai do site; `/evento/<id>` redireciona para a canônica. |
| Fundida em outra (registro de fusão do timeline) | Sai do site; redireciona para a ficha que ficou. |
| Removida do timeline (registro de remoção) | Sai do site e fica listada em `src/data/removidas.json`. O endereço antigo deixa de existir. |
| Achada no timeline com outro id | Sai do id antigo, que redireciona para o novo. |
| Sem par nenhum | Fica no site e aparece como órfã no relatório. |

Os registros de fusão e remoção lidos estão em `REGISTROS_TIMELINE`, no início do script (arquivos de `_data/classificacao-padroes/` do timeline). Uma remoção nova no timeline precisa de registro lá e de uma linha nessa lista; sem isso, a ficha vira órfã e continua no site.

Os redirecionamentos ficam em `src/data/redirects.json` e são lidos pelo `astro.config.mjs`. O `src/data/id-changes.json` guarda o histórico antigo de trocas de id (out/2026) e continua mostrando o aviso na página `/evento/[id]`.

- **Recorte do acervo:** eventos com data anterior a `1979-01-01` ficam de fora. Entradas com data `0001` também, porque são páginas de tag.
- **Proteção contra colisão de ids:** se o mesmo id tem títulos diferentes nos dois lados, a ficha do site não aparece em outro id do timeline e não há registro de fusão para esse id, o sync para com erro e não grava nada. Foi uma colisão assim que apagou Alckmin e Bornhausen (hoje #2166 e #2167) no timeline em jul/2026.
- **Posts:** o `.md` de cada ficha é copiado do timeline para `public/_posts` quando falta ou mudou. Todo arquivo de `public/_posts` que nenhuma ficha cita em `fonte_arquivo` é apagado: cópias que ficaram para trás quando o timeline renomeia um post, posts que não viraram ficha e arquivos soltos.

### Arquivos gravados

- `src/data/assuntos.json` — lido pelas páginas
- `data/lawfare-full.json`, `lawfare-full.json` (raiz), `data/index.json`, `data/lawfare-AAAA.json`
- `src/data/redirects.json`, `src/data/removidas.json`, `src/data/id-changes.json`
- `public/_posts/*.md`

## Erros que o processo evita

| Erro antigo | Causa | Proteção atual |
|---|---|---|
| `descricao` igual a `>` | O extrator lia o YAML linha a linha e não entendia `description: >`. | `lawfare_post_parser.py` lê o front matter com PyYAML. Se ainda escapar algum caso, `audit-json.mjs` bloqueia o build. |
| `fontes: ["N/A"]` | O extrator só lia a seção `## Referências`. | O parser lê qualquer seção de Fontes ou Referências. Na falta delas, usa os links do corpo. Links de busca (Perplexity, Google, busca da Wikipedia) não contam como fonte. |
| O mesmo id usado para eventos diferentes nos dois repositórios | Scripts de merge calculavam `max_id+1` sobre JSONs diferentes. | O sync usa os ids do timeline e registra cada mudança de id. |
| Fichas apagadas silenciosamente | Ids reatribuídos no site sem par no timeline. | O sync para com erro antes de gravar. |

## Regras de processo

- Ids novos são distribuídos **somente** sobre `lawfare-timeline/_data/lawfare.json`. O `lawfare-full.json` de abril/2026 do timeline está obsoleto e não deve ser usado para gerar ids.
- Não edite à mão os ids em `src/data/assuntos.json`. Corrija no timeline e rode o sync.
- Correções de conteúdo vão para o timeline; o sync as traz para o site. Não edite fichas à mão no site: a próxima sincronização sobrescreve.

## Histórico

- **2026-12-13:** o sync passou a trazer todos os campos do timeline, depois da auditoria Candeia (dez/2026). O site foi de 1.905 para 2.004 fichas: 157 novas (até a #2176), 36 duplicatas e 2 fusões viraram redirecionamentos, a #1971 redireciona para a #1828 e 19 fichas de dossiê removidas no timeline em 30/11/2026 (fatos falsos, sem lastro ou sem fonte) saíram do site.
