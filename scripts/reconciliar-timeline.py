"""Reconcile every public URL of lawfare-timeline with a destination on lawfare.site.

Phase 2 of the consolidation plan: the table written here is the single source
for the permanent redirects of Phase 3. Nothing is changed in either site.

Inputs:
  - the legacy sitemap (fetched, or a local copy with --sitemap)
  - ../lawfare-timeline/_posts/**/*.md (front matter -> URL Jekyll generates)
  - ../lawfare-timeline/_data/lawfare.json (owner of ids)
  - src/data/assuntos.json, redirects.json, removidas.json (this site)

Outputs (data/reconciliacao/):
  - tabela-reconciliacao.csv  one row per legacy URL
  - resumo.json               counts by class and action
  - colisoes.json             URLs that more than one post file generates

Usage:
  python scripts/reconciliar-timeline.py [--sitemap FILE] [--titulos-colisao FILE]
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

import yaml

SITE = Path(__file__).resolve().parent.parent
TIMELINE = Path(os.environ.get("LAWFARE_TIMELINE", SITE.parent / "lawfare-timeline"))
LEGACY_HOST = "https://lawfare-timeline.vercel.app"
OUT = SITE / "data" / "reconciliacao"
DATA_MINIMA = "1979-01-01"  # same cut as sync-from-timeline.py

# Legacy paginate value and this site's page size, to map /pageN/ roughly.
LEGACY_PER_PAGE = 22
SITE_PER_PAGE = 50

# Post folders that hold long-form pieces rather than single events.
PASTAS_ESPECIAIS = {"estudos": "estudo", "dossie": "dossie", "dragao-onca": "dragao-onca"}

CAMPOS = [
    "url_antiga",
    "secao",
    "classe",
    "acao",
    "destino",
    "destino_existe",
    "destino_provisorio",
    "id",
    "arquivo",
    "titulo",
    "data",
    "nota",
]


def norm_path(p: str) -> str:
    return p.replace("\\", "/").lstrip("./")


def norm_title(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def jekyll_slug(nome: str) -> str:
    """Jekyll's :title placeholder: Utils.slugify(slug, mode: "pretty", cased: true)."""
    nome = re.sub(r"[^\w._~!$&'()+,;=@]+", "-", nome, flags=re.UNICODE)
    return nome.strip("-")


def load_json(path: Path):
    with open(path, encoding="utf8") as fh:
        return json.load(fh)


def ler_sitemap(arquivo: str | None) -> list[str]:
    if arquivo:
        texto = Path(arquivo).read_text(encoding="utf8")
    else:
        with urllib.request.urlopen(f"{LEGACY_HOST}/sitemap.xml", timeout=60) as resp:
            texto = resp.read().decode("utf8")
    urls = re.findall(r"<loc>([^<]*)</loc>", texto)
    return [urllib.parse.unquote(re.sub(r"^https?://[^/]+", "", u)) for u in urls]


def ler_posts() -> dict[str, dict]:
    """Map each legacy post file to the URL Jekyll builds for it."""
    posts = {}
    for f in sorted((TIMELINE / "_posts").rglob("*.md")):
        texto = f.read_text(encoding="utf8")
        m = re.match(r"---\s*\n(.*?)\n---", texto, re.S)
        fm = (yaml.safe_load(m.group(1)) if m else None) or {}
        base = f.stem
        slug = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", base)
        url = fm.get("permalink") or f"/posts/{jekyll_slug(slug)}/"
        if not url.endswith("/") and "." not in url.rsplit("/", 1)[-1]:
            url += "/"
        rel = norm_path(str(f.relative_to(TIMELINE)))
        partes = rel.split("/")
        posts[rel] = {
            "url": url,
            "titulo": str(fm.get("title", "")).strip(),
            "data": base[:10] if re.match(r"\d{4}-\d{2}-\d{2}", base) else "",
            "pasta": partes[1] if len(partes) > 2 else "",
        }
    return posts


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sitemap", help="local copy of the legacy sitemap.xml")
    ap.add_argument(
        "--titulos-colisao",
        help="JSON {url: <title> served live} to pick which file wins a collision",
    )
    args = ap.parse_args()

    urls = ler_sitemap(args.sitemap)
    posts = ler_posts()

    fichas = load_json(SITE / "src" / "data" / "assuntos.json")
    fichas = fichas["assuntos"] if isinstance(fichas, dict) else fichas
    ficha_por_arquivo = {norm_path(x["fonte_arquivo"]): x for x in fichas if x.get("fonte_arquivo")}
    ids_site = {x["id"] for x in fichas}
    ficha_por_titulo: dict[str, list[dict]] = defaultdict(list)
    for x in fichas:
        ficha_por_titulo[norm_title(x["titulo"])].append(x)
    redirects = {int(k): v for k, v in load_json(SITE / "src" / "data" / "redirects.json").items()}
    removidas = {int(k): v for k, v in load_json(SITE / "src" / "data" / "removidas.json").items()}

    tl = load_json(TIMELINE / "_data" / "lawfare.json")["assuntos"]
    tl_por_arquivo = {norm_path(x["fonte_arquivo"]): x for x in tl if x.get("fonte_arquivo")}

    # Decisions taken in the timeline for posts that had no corpus entry
    # (scripts/importar_posts_sem_id.py): study, duplicate or waiting for a source.
    decisao_por_arquivo: dict[str, dict] = {}
    for reg in sorted((TIMELINE / "_data" / "classificacao-padroes").glob("importacao-posts-sem-id-*.json")):
        for d in load_json(reg).get("decisoes", []):
            decisao_por_arquivo[norm_path(d["post"])] = {**d, "registro": reg.stem}

    categorias_site = {p.name for p in (SITE / "src" / "pages" / "categoria").glob("*")}
    categorias_site |= {x["categoria"] for x in fichas}
    total_paginas_site = -(-len(fichas) // SITE_PER_PAGE)
    # Pages of /estudos/ and /dragao-onca/ (scripts/importar-secoes.py) and
    # the documents it copied.
    secoes_json = SITE / "src" / "data" / "secoes.json"
    urls_secoes = {p["url"] for p in load_json(secoes_json)} if secoes_json.exists() else set()
    urls_secoes |= {"/estudos/", "/dragao-onca/"}

    # Year archives as src/lib/anos.ts builds them: one per year from 2003,
    # one for everything before.
    anos_site = {
        "ate-2002" if int(x["data_evento"][:4]) < 2003 else x["data_evento"][:4]
        for x in fichas if re.match(r"\d{4}", x.get("data_evento") or "")
    }

    arquivos_por_url: dict[str, list[str]] = defaultdict(list)
    for rel, p in posts.items():
        arquivos_por_url[p["url"]].append(rel)

    titulos_vivos = load_json(Path(args.titulos_colisao)) if args.titulos_colisao else {}

    def linha(url, secao, classe, acao, destino="", **extra):
        destino_existe = ""
        if destino:
            destino_existe = "sim" if destino_valido(destino) else "nao"
        return {
            "url_antiga": url,
            "secao": secao,
            "classe": classe,
            "acao": acao,
            "destino": destino,
            "destino_existe": destino_existe,
            "destino_provisorio": "",
            "id": extra.get("id", ""),
            "arquivo": extra.get("arquivo", ""),
            "titulo": extra.get("titulo", ""),
            "data": extra.get("data", ""),
            "nota": extra.get("nota", ""),
        }

    def destino_valido(destino: str) -> bool:
        m = re.fullmatch(r"/evento/(\d+)", destino)
        if m:
            return int(m.group(1)) in ids_site
        m = re.fullmatch(r"/categoria/([^/]+)/1/", destino)
        if m:
            return m.group(1) in categorias_site
        if destino in urls_secoes:
            return True
        if re.fullmatch(r"/(estudos|dragao-onca)/arquivos/.+", destino):
            return (SITE / "public" / destino.lstrip("/")).is_file()
        m = re.fullmatch(r"/timeline/([^/]+)/", destino)
        if m:
            return m.group(1) in anos_site
        m = re.fullmatch(r"/pagina/(\d+)/", destino)
        if m:
            return 1 <= int(m.group(1)) <= total_paginas_site
        return destino in {"/", "/timeline/", "/tags/", "/sobre/", "/roteiro/", "/qualificadores/", "/teia/"}

    def escolher_arquivo(url: str, arquivos: list[str]) -> tuple[str, str]:
        """Pick the file a URL serves. Returns (file, note)."""
        if len(arquivos) == 1:
            return arquivos[0], ""
        vivo = titulos_vivos.get(url)
        if vivo:
            alvo = norm_title(vivo)
            for a in arquivos:
                if norm_title(posts[a]["titulo"]) == alvo:
                    return a, f"colisão de {len(arquivos)} arquivos; vence o título servido hoje"
        # Prefer a file that became a ficha, then the newest one.
        com_ficha = [a for a in arquivos if a in ficha_por_arquivo]
        escolhido = sorted(com_ficha or arquivos)[-1]
        return escolhido, f"colisão de {len(arquivos)} arquivos; vencedor não confirmado"

    def classificar_post(url: str) -> dict:
        arquivos = arquivos_por_url.get(url, [])
        if not arquivos:
            return linha(url, "post", "sem-arquivo", "revisar", "/",
                         nota="no sitemap, mas nenhum .md de _posts gera esta URL")
        arq, nota = escolher_arquivo(url, arquivos)
        p = posts[arq]
        base = dict(arquivo=arq, titulo=p["titulo"], data=p["data"], nota=nota)

        ficha = ficha_por_arquivo.get(arq)
        if ficha:
            return linha(url, "post", "ficha", "redirect", f"/evento/{ficha['id']}", id=ficha["id"], **base)

        # Same event in another file: identical title, and same date or a title
        # that only one ficha carries.
        candidatas = ficha_por_titulo.get(norm_title(p["titulo"]), [])
        mesma_data = [x for x in candidatas if x["data_evento"][:10] == p["data"]]
        par = mesma_data[0] if mesma_data else (candidatas[0] if len(candidatas) == 1 else None)
        if par and arq not in tl_por_arquivo:
            return linha(url, "post", "copia-de-ficha", "redirect", f"/evento/{par['id']}", id=par["id"],
                         **{**base, "nota": f"mesmo título da ficha #{par['id']} (arquivo {norm_path(par['fonte_arquivo'])})"})

        entrada = tl_por_arquivo.get(arq)
        tid = entrada["id"] if entrada else None
        if tid is not None and tid in ids_site:
            return linha(url, "post", "ficha", "redirect", f"/evento/{tid}", id=tid,
                         **{**base, "nota": (nota + "; " if nota else "") + "casado pelo id do timeline"})
        if tid is not None and tid in redirects:
            r = redirects[tid]
            return linha(url, "post", "duplicata", "redirect", f"/evento/{r['novo_id']}", id=tid,
                         **{**base, "nota": f"{r['motivo']} de #{r['novo_id']}"})
        if tid is not None and tid in removidas:
            r = removidas[tid]
            cat = entrada.get("categoria", "")
            return linha(url, "post", "removida", "redirect-indice", f"/categoria/{cat}/1/", id=tid,
                         **{**base, "nota": f"removida no timeline ({r['registro_timeline']})"})

        if p["data"] and p["data"] < DATA_MINIMA:
            return linha(url, "post", "fora-do-recorte", "descartar", "/",
                         **{**base, "nota": "texto anterior a 1979, não é evento; fica só no arquivo legado"})

        if p["pasta"] in PASTAS_ESPECIAIS:
            tipo = PASTAS_ESPECIAIS[p["pasta"]]
            slug = url.rstrip("/").rsplit("/", 1)[-1]
            destino = f"/{'dragao-onca' if tipo == 'dragao-onca' else 'estudos'}/{slug}/"
            return linha(url, "post", f"pagina-especial-{tipo}", "criar-pagina", destino,
                         id=tid if tid is not None else "", **base)

        if entrada:
            motivo = "não entrou no site"
            if (entrada.get("meta") or {}).get("duplicata_de"):
                motivo = f"duplicata de #{entrada['meta']['duplicata_de']} sem redirect no site"
            return linha(url, "post", "evento-nao-migrado", "importar", f"/evento/{tid}", id=tid,
                         **{**base, "nota": motivo})
        decisao = decisao_por_arquivo.get(arq)
        if decisao and decisao["decisao"] == "estudo":
            slug = url.rstrip("/").rsplit("/", 1)[-1]
            return linha(url, "post", "pagina-especial-estudo", "criar-pagina", f"/estudos/{slug}/",
                         **{**base, "nota": f"{decisao['motivo']} ({decisao['registro']})"})
        alvo = decisao.get("id") if decisao else None
        if alvo is not None and alvo not in ids_site and alvo in redirects:
            alvo = redirects[alvo]["novo_id"]
        if decisao and decisao["decisao"] in ("duplicata", "ja-no-corpus") and alvo in ids_site:
            return linha(url, "post", "duplicata", "redirect", f"/evento/{alvo}", id=alvo,
                         **{**base, "nota": f"{decisao['motivo']} ({decisao['registro']})"})
        if decisao and decisao["decisao"] == "pendente-fonte":
            return linha(url, "post", "evento-pendente-fonte", "aguardar-fonte", "",
                         **{**base, "nota": f"{decisao['motivo']} ({decisao['registro']})"})
        if decisao and decisao["decisao"] == "descartada":
            # No verifiable source was found: the legacy URL lands on its year.
            ano = str(base.get("data") or "")[:4]
            return linha(url, "post", "evento-descartado", "descartar", f"/timeline/{ano}/" if ano else "/",
                         **{**base, "nota": f"sem fonte verificável: {decisao['motivo']} ({decisao['registro']})"})
        return linha(url, "post", "evento-sem-id", "importar", "",
                     **{**base, "nota": "post fora de _data/lawfare.json: precisa de id no timeline"})

    def classificar_outra(url: str) -> dict:
        partes = [x for x in url.split("/") if x]
        primeiro = partes[0] if partes else ""

        if url == "/":
            return linha(url, "home", "indice", "redirect", "/")
        m = re.fullmatch(r"page(\d+)", primeiro)
        if m and len(partes) == 1:
            n = int(m.group(1))
            alvo = min(total_paginas_site, (n - 1) * LEGACY_PER_PAGE // SITE_PER_PAGE + 1)
            destino = "/" if alvo == 1 else f"/pagina/{alvo}/"
            return linha(url, "paginacao", "indice", "redirect", destino,
                         nota="página aproximada pela ordem cronológica")
        if primeiro in ("categories", "featured_categories") or (len(partes) == 1 and primeiro in categorias_site):
            cat = partes[1] if primeiro in ("categories", "featured_categories") and len(partes) > 1 else (
                primeiro if primeiro in categorias_site else "")
            if cat and cat in categorias_site:
                return linha(url, "categoria", "indice", "redirect", f"/categoria/{cat}/1/")
            return linha(url, "categoria", "indice", "redirect", "/",
                         nota=f"categoria '{cat or url}' não existe no site")
        if primeiro in ("tags", "featured_tags") or (len(partes) == 1 and primeiro in ("felipe-neto", "censura", "destaques")):
            return linha(url, "tag", "indice", "redirect", "/tags/",
                         nota="mapear para /tag/{slug}/1/ quando a tag existir")
        if primeiro == "timeline":
            if len(partes) == 2 and (re.fullmatch(r"(19|20)\d\d", partes[1]) or partes[1] == "ate-2002"):
                return linha(url, "timeline", "indice", "mesma-url", f"/timeline/{partes[1]}/",
                             nota=f"arquivo anual {partes[1]}: mesma URL no site")
            if len(partes) == 1:
                return linha(url, "timeline", "indice", "mesma-url", "/timeline/")
            return linha(url, "timeline", "revisar", "revisar", "/")
        if primeiro in ("about", "about.html", "contact.html", "methodology.html"):
            return linha(url, "pagina", "institucional", "redirect",
                         "/qualificadores/" if "methodology" in primeiro else "/sobre/")
        if primeiro == "assets":
            return linha(url, "assets", "fora-do-escopo", "descartar", "/",
                         nota="material de curso sem relação com o acervo")
        ultimo = partes[-1] if partes else ""
        if re.search(r"\.(pdf|epub|png|jpe?g|svg|zip|csv|json|md)$", ultimo, re.I):
            secao = "dragao-onca" if primeiro in ("odragaoeaonca", "dragao-onca") else primeiro
            pasta = "dragao-onca" if secao == "dragao-onca" else "estudos"
            return linha(url, secao, "arquivo-estatico", "copiar-arquivo", f"/{pasta}/arquivos/{ultimo}",
                         nota="documento publicado; copiar o arquivo, não criar página")
        if primeiro in ("odragaoeaonca", "dragao-onca") or primeiro.startswith("dragao-onca-"):
            slug = re.sub(r"\.html$", "", partes[-1]) if partes else ""
            slug = re.sub(r"^dragao-onca-", "", slug)
            destino = "/dragao-onca/" if slug in ("", "dragao-onca", "odragaoeaonca", "index", "index.legacy", "index.prev") else f"/dragao-onca/{slug}/"
            return linha(url, "dragao-onca", "pagina-especial-dragao-onca", "criar-pagina", destino,
                         nota="seção /dragao-onca/ ainda não existe; ver Fase 3")
        if primeiro == "book":
            return linha(url, "raiz", "indice", "redirect", "/estudos/",
                         nota="aba do tema Chirpy que só redirecionava para a categoria Estudos")
        if primeiro in ("artigos", "vazatoga", "vazatoga2", "suntzu") or url.endswith(".html"):
            slug = re.sub(r"\.html$", "", partes[-1]) if partes else primeiro
            slug = re.sub(r"[^a-z0-9-]+", "-", norm_title(slug).replace(" ", "-")).strip("-")
            return linha(url, primeiro if primeiro in ("artigos", "vazatoga", "vazatoga2", "suntzu") else "raiz",
                         "pagina-especial-estudo", "criar-pagina", f"/estudos/{slug}/",
                         nota="seção /estudos/ ainda não existe; ver Fase 3")
        return linha(url, "outra", "revisar", "revisar", "/")

    linhas = []
    vistos = set()
    for url in urls:
        if url in vistos:
            continue
        vistos.add(url)
        e_post = url.startswith("/posts/") or url in arquivos_por_url
        linhas.append(classificar_post(url) if e_post else classificar_outra(url))

    # Post files that produce no sitemap URL: say so, so nothing disappears silently.
    urls_set = set(vistos)
    for rel, p in posts.items():
        if p["url"] not in urls_set:
            l = classificar_post(p["url"])
            l["secao"] = "post-fora-do-sitemap"
            l["nota"] = "; ".join(x for x in (l["nota"], "URL ainda não publicada no legado") if x)
            linhas.append(l)
            urls_set.add(p["url"])

    # Until the final page exists, every URL still needs a live target: the
    # nearest index that exists today. Never a bare 404.
    for l in linhas:
        if l["destino_existe"] == "sim":
            l["destino_provisorio"] = l["destino"]
            continue
        secao = l["destino"].split("/")[1] if l["destino"].startswith(("/estudos/", "/dragao-onca/")) else ""
        if secao and f"/{secao}/" in urls_secoes:
            l["destino_provisorio"] = f"/{secao}/"
            continue
        cat = ""
        if l["arquivo"]:
            partes = l["arquivo"].split("/")
            cat = partes[1] if len(partes) > 2 else ""
        elif l["classe"] == "pagina-especial-dragao-onca" or l["destino"].startswith("/dragao-onca/"):
            cat = "dragao-onca"
        elif l["classe"] == "pagina-especial-estudo":
            cat = "estudos"
        l["destino_provisorio"] = f"/categoria/{cat}/1/" if cat in categorias_site else "/"

    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "tabela-reconciliacao.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(linhas)

    colisoes = {u: a for u, a in arquivos_por_url.items() if len(a) > 1}
    with open(OUT / "colisoes.json", "w", encoding="utf8") as fh:
        json.dump(colisoes, fh, ensure_ascii=False, indent=2)

    resumo = {
        "urls_sitemap": len(vistos),
        "posts_md": len(posts),
        "fichas_site": len(fichas),
        "por_classe": dict(Counter(l["classe"] for l in linhas).most_common()),
        "por_acao": dict(Counter(l["acao"] for l in linhas).most_common()),
        "por_secao": dict(Counter(l["secao"] for l in linhas).most_common()),
        "destino_inexistente": sum(1 for l in linhas if l["destino_existe"] != "sim"),
        "sem_destino_provisorio": sum(1 for l in linhas if not l["destino_provisorio"]),
        "colisoes": len(colisoes),
    }
    with open(OUT / "resumo.json", "w", encoding="utf8") as fh:
        json.dump(resumo, fh, ensure_ascii=False, indent=2)
    print(json.dumps(resumo, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
