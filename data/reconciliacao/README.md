# Reconciliação lawfare-timeline → lawfare.site

Fase 2 do plano único de consolidação. Cada URL pública do lawfare-timeline
recebe um destino no lawfare.site. A tabela é a fonte única dos redirects da
Fase 3.

Gerado em 2026-12-20 e refeito em 2026-12-21, depois da importação dos
posts sem id no timeline, por [`scripts/reconciliar-timeline.py`](../../scripts/reconciliar-timeline.py).

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `tabela-reconciliacao.csv` | Uma linha por URL antiga (2.765) |
| `resumo.json` | Contagens por classe, ação e seção |
| `colisoes.json` | URLs geradas por mais de um arquivo `.md` (52) |
| `titulos-colisao.json` | Título que cada URL em colisão serve hoje, para saber qual arquivo vence |

Colunas da tabela: `url_antiga`, `secao`, `classe`, `acao`, `destino`
(endereço final), `destino_existe` (se o destino já existe no site),
`destino_provisorio` (endereço que existe hoje, usado até a página final ser
criada), `id`, `arquivo`, `titulo`, `data` e `nota`.

## De onde vem a diferença entre 2.246 posts e 2.056 fichas

O sitemap publicado do legado tem 2.232 URLs em `/posts/` e 3 posts com
permalink em `/timeline/{id}/`. Há ainda 11 posts no repositório que entraram
depois do último deploy. São 2.246 ao todo:

| Classe | Posts | Destino |
|---|---:|---|
| `ficha` | 1.968 | `/evento/{id}`, casado pelo arquivo de origem da ficha |
| `copia-de-ficha` | 49 | Ficha com o mesmo título e data, que veio de outro arquivo |
| `duplicata` | 15 | Ficha canônica, conforme `src/data/redirects.json` ou o registro de importação |
| `pagina-especial-estudo` | 147 | Estudos e painéis (códigos T), viram `/estudos/{slug}/` |
| `pagina-especial-dragao-onca` | 24 | Capítulos da série, viram `/dragao-onca/{slug}/` |
| `pagina-especial-dossie` | 1 | Página própria |
| `evento-pendente-fonte` | 30 | Eventos sem fonte com endereço; ficam fora do corpus até ter fonte |
| `fora-do-recorte` | 12 | Textos de 1855/1900 (Chefe Seattle, Marco Aurélio etc.), não são eventos |

Portanto, 2.032 URLs de post têm ficha de destino, 172 viram páginas
próprias, 30 esperam fonte e 12 ficam só no arquivo legado.

### Os 107 posts sem id (resolvido em 2026-12-21)

O timeline decidiu cada post com `scripts/importar_posts_sem_id.py`. O registro
fica em `_data/classificacao-padroes/importacao-posts-sem-id-2026-12-21.json`,
e a reconciliação o lê:

- **52 importados** como #2180–#2231 e trazidos pelo sync. Entraram sem padrão,
  dimensão e gravidade, porque os códigos dos posts vinham do glossário antigo.
- **20 estudos** (códigos T, dossiês por ministro, análises na raiz de `_posts`)
  vão para `/estudos/{slug}/`.
- **5 duplicatas** de fichas que já existem: Escudo das Américas (#2063), IPC
  (#1098), visita de Flávio Bolsonaro a Trump (#1573), e dois posts cujo id no corpus é uma duplicata já redirecionada
  (rota de Corumbá → #1492, busca contra a fonte de jornalista → #1849).
- **30 pendentes de fonte**: governo 13, stf 5, operacoes 5, decano 4, lawfare 2
  e crise-diplomatica 1. Dezoito vêm de lotes com citação sem link e doze só
  têm Wikipedia, vídeo ou rede social como fonte. Até ganharem fonte, o
  redirect provisório vai para a categoria.

Os 2 eventos que já tinham id no timeline (15 e 17/12) entraram no mesmo sync.

## Outras 519 URLs do legado

| Seção | URLs | Ação |
|---|---:|---|
| `/pageN/` | 227 | Redirect para `/pagina/N/` aproximada (22 → 50 por página) |
| Série (`/odragaoeaonca/`, `/dragao-onca/`, `/dragao-onca-*.html`) | 81 | Páginas em `/dragao-onca/` (desde 2026-12-21) |
| PDFs da série | 14 | Copiados para `/dragao-onca/arquivos/`; são documentos, não páginas |
| Páginas HTML soltas na raiz | 48 | Páginas em `/estudos/` (exceto `/book/` e `/biblioteca.html`, sem origem) |
| `/artigos/`, `/vazatoga/`, `/suntzu/` | 47 | Páginas em `/estudos/` |
| Categorias e `featured_categories` | 58 | `/categoria/{slug}/1/` (o site não serve `/categoria/{slug}/` sem a página) |
| `/timeline/` e arquivos anuais (`/timeline/2003/` a `/timeline/2026/`, `ate-2002`) | 26 | Mesma URL: o site tem o índice e uma página por ano desde 2026-12-21 |
| Tags | 7 | `/tags/` |
| `/about`, `/contact`, `/methodology` | 4 | `/sobre/` e `/qualificadores/` |
| `/assets/python/*` | 6 | Descartar: material de curso sem relação com o acervo |

## Como o cruzamento foi feito

1. Toda URL gerada por um arquivo de `_posts` é tratada como post, qualquer que seja o prefixo.
2. A URL de cada post é calculada como o Jekyll a calcula: usa o `permalink` do front matter quando ele existe; quando não existe, usa o nome do arquivo sem a data, normalizado como o `slugify` do Jekyll (junta hífens repetidos e corta os das pontas).
3. O post é ligado à ficha pelo campo `fonte_arquivo`, que o sync grava em cada ficha. Se não houver ficha com esse arquivo, procura-se o id em `_data/lawfare.json` do timeline e, em seguida, nos registros de duplicata e de remoção.
4. Se o arquivo não está no índice do timeline, mas há uma ficha com o mesmo título (e a mesma data, quando o título se repete), o post é uma cópia e vai para essa ficha. Nenhum `.md` é origem de mais de uma ficha; as origens repetidas são lotes JSON e 23 fichas com `N/A`, que não têm post no legado.
5. Quando mais de um arquivo gera a mesma URL (colisão), vence o arquivo cujo título é o servido hoje pelo legado.

Conferências: todo destino provisório e todo destino final marcado `sim` existe no build atual (`dist/`). Em 1.951 dos 1.973 pares post → ficha, os títulos são
praticamente iguais. Os 8 pares com título muito diferente são frases de
ministros cujo título foi reescrito nas auditorias; o arquivo de origem é o
mesmo, então o par está certo.

## Taxonomia

Os padrões P01–P12 da série e as tags P das fichas usam a mesma referência
canônica: a seção 7b de `src/data/METHODOLOGY.md`, publicada em
`/qualificadores`. Ela foi ampliada para P01–P14, com subpadrões. Não há
correspondência a traduzir, só a versão: a série cita a metodologia v2.2
(P01–P12), e P13, P14, P04b, P06-B/C e P13-B/C vieram depois. Falta conferir
isso no repositório da série O Dragão e a Onça, que não está nesta máquina.

## Decisões pendentes

- **Os 30 pendentes de fonte:** achar reportagem, ato oficial ou autos para cada um e importar, ou registrar o descarte.
- **`/book/` e `/biblioteca.html`:** o legado gera essas páginas, mas não há arquivo de origem no repositório. O redirect provisório vai para `/estudos/`.
- **Os 12 textos fora do recorte:** ficam só no repositório congelado. O redirect provisório vai para a home.

## Seções /estudos/ e /dragao-onca/

`scripts/importar-secoes.py` lê esta tabela e o timeline e monta as duas seções:

- **Páginas HTML do legado** (dossiês, painéis, capítulos e linhas do tempo da
  série) são copiadas como foram feitas para `public/{secao}/{slug}/index.html`.
  Os links internos passam pela tabela, os arquivos que elas usam vão para
  `public/{secao}/arquivos/`, e cada página ganha canonical no lawfare.site e um
  botão de volta. Quando o mesmo destino tem mais de uma origem (raiz do timeline
  e submódulo `odragaoeaonca`), vence o arquivo com commit mais recente.
- **Estudos em Markdown** vão para `src/data/secoes/` e o Astro os renderiza com
  o layout do site.
- `src/data/secoes.json` lista as páginas; `src/data/mapa-legado.json` leva cada
  endereço antigo ao destino daqui (usado nos links das fichas);
  `src/data/citacoes.json` alimenta o bloco "Citado em" das fichas.

## Redirects 308 do legado

`scripts/gerar-redirects-legado.py` transforma esta tabela nos redirects que
aposentam os dois sites antigos. Cada URL vai para o `destino` quando ele
existe e, se não existe, para o `destino_provisorio`.

- **lawfare-timeline.vercel.app:** Routing Middleware em
  `lawfare-timeline/docs/middleware.js` (o projeto na Vercel publica `docs/`).
  São 2.995 endereços: é demais para o `vercel.json`, e a conta só permite
  1.000 bulk redirects. O middleware ignora maiúsculas, barra final e
  `index.html`, e não toca em arquivos (imagens, PDFs), porque as fichas daqui
  ainda usam `/assets/img` de lá. Os 102 renomes de slug do legado ficam em
  `renomes-legado.json` e vão direto ao destino final. As listagens de tag
  têm uma regra curinga em `docs/vercel.json`.
- **odragaoeaonca.vercel.app:** `redirects` no `vercel.json` da série e um
  `service-worker.js` que apaga o cache antigo e se desregistra.

Depois de mudar a tabela, rode o gerador e publique os dois repositórios.

## Para refazer

```bash
python scripts/importar-secoes.py
python scripts/reconciliar-timeline.py --titulos-colisao data/reconciliacao/titulos-colisao.json
python scripts/gerar-redirects-legado.py   # escreve nos repositórios do legado
```

Rode o importador antes da reconciliação: é ele que cria os destinos que a
tabela confere. As pastas geradas são apagadas e refeitas a cada execução.

Sem `--sitemap`, o sitemap é baixado do legado. O caminho do timeline segue
`LAWFARE_TIMELINE`, como no sync. Se surgirem colisões novas, atualize
`titulos-colisao.json` com o `og:title` servido em cada URL.
