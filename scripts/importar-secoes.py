#!/usr/bin/env python3
"""Import the /estudos/ and /dragao-onca/ sections from the legacy timeline.

Reads data/reconciliacao/tabela-reconciliacao.csv (built by
reconciliar-timeline.py) and ../lawfare-timeline, then writes:

  public/estudos/<slug>/index.html      legacy standalone HTML pages, links rewritten
  public/dragao-onca/<slug>/index.html  idem, for the series
  public/<secao>/arquivos/...           PDFs and the assets those pages use
  public/dragao-onca/viewer/*.md        X Articles read by the series viewer
  src/data/secoes/<secao>/<slug>.md     Markdown studies, rendered by Astro
  src/data/secoes.json                  manifest of every page of both sections
  src/data/mapa-legado.json             legacy path -> address on this site
  src/data/citacoes.json                ficha id -> pages that cite it

The generated folders are wiped on every run. Run reconciliar-timeline.py
again afterwards so the table marks these destinations as existing.
"""
from __future__ import annotations

import csv
import os
import html
import json
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

SITE = Path(__file__).resolve().parent.parent
TIMELINE = Path(os.environ.get("LAWFARE_TIMELINE", SITE.parent / "lawfare-timeline"))
TABELA = SITE / "data" / "reconciliacao" / "tabela-reconciliacao.csv"
PUBLIC = SITE / "public"
DADOS = SITE / "src" / "data"
SECOES = ("estudos", "dragao-onca")
SITE_URL = "https://www.lawfare.site"
LEGADO_HOSTS = {
    "lawfare-timeline.vercel.app": "",
    "odragaoeaonca.vercel.app": "/odragaoeaonca",
}
# Destinations served by Astro pages, never by a copied HTML file.
INDICES = {"/estudos/", "/dragao-onca/"}
ASSET_MAX = 8 * 1024 * 1024
ROTULO = {"estudos": "Estudo", "dragao-onca": "O Dragão e a Onça"}
# Legacy site-wide icons and their equivalents here.
ICONES = {
    "/apple-touch-icon.png": "/icons/apple-touch-icon.png",
    "/public/icons/icon-32.png": "/icons/icon-192.png",
    "/favicon.ico": "/favicon.svg",
}


def git_data(arquivo: Path) -> str:
    """Last commit date of a file, in whichever repo holds it ('' if none)."""
    repo = TIMELINE / "odragaoeaonca" if "odragaoeaonca" in arquivo.relative_to(TIMELINE).parts else TIMELINE
    out = subprocess.run(
        ["git", "-C", str(repo), "log", "-1", "--format=%cs", "--", str(arquivo.relative_to(repo))],
        capture_output=True, text=True, encoding="utf-8",
    )
    return out.stdout.strip()


def chave(caminho: str) -> str:
    """Normalized legacy path used as lookup key."""
    p = unquote(urlsplit(caminho).path or "/")
    if not p.startswith("/"):
        p = "/" + p
    if p.endswith("/index.html"):
        p = p[: -len("index.html")]
    if not p.endswith("/") and not re.search(r"\.[a-z0-9]{1,5}$", p, re.I):
        p += "/"
    return p.lower()


def ler(arquivo: Path) -> str:
    raw = arquivo.read_bytes()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def arquivo_legado(url: str) -> Path | None:
    """Repo file that the legacy site served at this URL."""
    rel = unquote(urlsplit(url).path).lstrip("/")
    # Jekyll pages kept as Markdown at the repo root (biblioteca.md -> /biblioteca.html).
    fonte_md = re.sub(r"\.html$", "", rel.rstrip("/")) + ".md"
    for c in (rel, rel + "index.html", rel.rstrip("/") + ".html", rel.rstrip("/") + "/index.html", fonte_md):
        p = TIMELINE / c
        if c and p.is_file():
            return p
    return None


def main() -> int:
    linhas = list(csv.DictReader(TABELA.open(encoding="utf-8-sig")))

    # 1. What each section will hold: one source per destination.
    candidatos: dict[str, list[tuple[dict, Path]]] = defaultdict(list)
    arquivos_estaticos: dict[str, Path] = {}
    for l in linhas:
        if l["acao"] not in ("criar-pagina", "copiar-arquivo"):
            continue
        destino = l["destino"]
        if not destino.startswith(tuple(f"/{s}/" for s in SECOES)):
            continue
        if l["acao"] == "copiar-arquivo":
            fonte = arquivo_legado(l["url_antiga"])
            if fonte:
                arquivos_estaticos[destino] = fonte
            continue
        fonte = TIMELINE / l["arquivo"] if l["arquivo"] else arquivo_legado(l["url_antiga"])
        if fonte and fonte.is_file() and destino not in INDICES:
            candidatos[destino].append((l, fonte))

    paginas: dict[str, dict] = {}
    for destino, opcoes in candidatos.items():
        # Newest commit wins; on a tie, the larger file.
        _, fonte = max(opcoes, key=lambda o: (git_data(o[1]), o[1].stat().st_size))
        secao = destino.split("/")[1]
        paginas[destino] = {
            "secao": secao,
            "slug": destino.strip("/").split("/", 1)[1],
            "url": destino,
            "tipo": "post" if fonte.suffix == ".md" else "pagina",
            "fonte": fonte.relative_to(TIMELINE).as_posix(),
            "urls_antigas": sorted({o[0]["url_antiga"] for o in opcoes}),
        }

    existentes = set(paginas) | set(arquivos_estaticos) | INDICES

    # 2. Legacy path -> address here, for every row of the table.
    mapa: dict[str, str] = {}
    for l in linhas:
        if l["acao"] == "descartar":
            continue
        destino = l["destino"]
        alvo = destino if (destino in existentes or l["destino_existe"] == "sim") else l["destino_provisorio"]
        if alvo:
            k = chave(l["url_antiga"])
            mapa[k] = alvo
            if k.endswith(".html"):
                mapa.setdefault(k[: -len(".html")] + "/", alvo)

    # Several pages link to a sibling by a folder it never lived in
    # (artigos/x.html for x.html): match by file name when that is unambiguous.
    por_nome: dict[str, set[str]] = defaultdict(set)
    for k, alvo in mapa.items():
        if k.endswith(".html"):
            por_nome[k.rsplit("/", 1)[-1]].add(alvo)

    def resolver(url_pagina: str, valor: str, secao: str, pasta_saida: str) -> str | None:
        """New value for an href/src found in a legacy page, or None to keep it."""
        v = valor.strip()
        if not v or v.startswith(("#", "mailto:", "tel:", "data:", "javascript:", "{", "$")) or "${" in v:
            return None
        partes = urlsplit(v)
        if partes.scheme in ("http", "https"):
            prefixo = LEGADO_HOSTS.get(partes.netloc.lower())
            if prefixo is None:
                return None
            absoluto = prefixo + (partes.path or "/")
        elif partes.scheme:
            return None
        else:
            absoluto = urlsplit(urljoin("https://legado" + url_pagina, v)).path
        resto = (f"?{partes.query}" if partes.query else "") + (f"#{partes.fragment}" if partes.fragment else "")
        k = chave(absoluto)
        if k in mapa:
            return mapa[k] + resto
        if k in ICONES:
            return ICONES[k]
        nome = k.rsplit("/", 1)[-1]
        if nome.endswith(".html") and len(por_nome.get(nome, ())) == 1:
            return next(iter(por_nome[nome])) + resto
        if k == "/odragaoeaonca/" or k == "/dragao-onca/":
            return "/dragao-onca/" + resto
        fonte = TIMELINE / unquote(absoluto).lstrip("/")
        if not fonte.is_file():
            # Series pages copied to the timeline root still point at the
            # series' own root (/public/x.webp lives in odragaoeaonca/public/).
            fonte = TIMELINE / "odragaoeaonca" / unquote(absoluto).lstrip("/")
        # Jekyll never published "_" folders, and scripts are not documents.
        publicavel = fonte.is_file() and not any(
            parte.startswith("_") for parte in fonte.relative_to(TIMELINE).parts
        ) and fonte.suffix.lower() not in (".html", ".htm", ".py", ".sh", ".ps1")
        if publicavel and fonte.stat().st_size <= ASSET_MAX:
            rel = fonte.relative_to(TIMELINE).as_posix()
            destino = PUBLIC / secao / "arquivos" / rel
            destino.parent.mkdir(parents=True, exist_ok=True)
            if not destino.exists():
                shutil.copy2(fonte, destino)
            return f"/{secao}/arquivos/{rel}" + resto
        if (PUBLIC / unquote(absoluto).lstrip("/")).is_file():
            return absoluto + resto
        # Anything else stays where the legacy site still serves it.
        host = "https://odragaoeaonca.vercel.app" if absoluto.startswith("/odragaoeaonca/") else "https://lawfare-timeline.vercel.app"
        caminho = absoluto[len("/odragaoeaonca"):] if host.startswith("https://odragao") else absoluto
        return host + caminho + resto

    # 3. Clean previous output.
    for s in SECOES:
        shutil.rmtree(PUBLIC / s, ignore_errors=True)
        shutil.rmtree(DADOS / "secoes" / s, ignore_errors=True)

    citacoes: dict[int, list[dict]] = defaultdict(list)
    attr = re.compile(r"""(\b(?:href|src|action|poster)\s*=\s*)(["'])(.*?)\2""", re.I | re.S)

    for destino, p in sorted(paginas.items()):
        fonte = TIMELINE / p["fonte"]
        url_legada = p["urls_antigas"][0]
        p["data"] = git_data(fonte)
        if p["tipo"] == "pagina":
            doc = ler(fonte)
            doc = attr.sub(
                lambda m: m.group(1) + m.group(2)
                + (html.escape(novo, quote=True) if (novo := resolver(url_legada, html.unescape(m.group(3)), p["secao"], destino)) is not None else m.group(3))
                + m.group(2),
                doc,
            )
            # Links the series builds in JavaScript.
            doc = re.sub(r"(['\"`])(?:\./)?timeline/timeline-\$\{([^}]+)\}\.html\1", r"\1/dragao-onca/timeline-${\2}/\1", doc)
            titulo = re.search(r"<title[^>]*>(.*?)</title>", doc, re.I | re.S)
            # "Title | lawfare-timeline", "Title | República Sequestrada": keep the title.
            p["titulo"] = html.unescape(re.sub(r"\s+", " ", titulo.group(1))).split(" | ")[0].strip() if titulo else p["slug"]
            desc = re.search(r"""<meta\s+name=["']description["']\s+content=["'](.*?)["']""", doc, re.I | re.S)
            p["descricao"] = html.unescape(desc.group(1)).strip() if desc else ""
            canonical = f'<link rel="canonical" href="{SITE_URL}{destino}">'
            doc, n = re.subn(r"<link[^>]+rel=[\"']canonical[\"'][^>]*>", canonical, doc, flags=re.I)
            if not n:
                doc = re.sub(r"</head>", canonical + "\n</head>", doc, count=1, flags=re.I)
            doc = re.sub(r"(<meta[^>]+property=[\"']og:url[\"'][^>]+content=[\"'])[^\"']*", rf"\g<1>{SITE_URL}{destino}", doc, flags=re.I)
            volta = (
                '<a href="/{s}/" data-pagefind-ignore style="position:fixed;left:12px;bottom:12px;z-index:2147483000;'
                'font:600 12px/1 system-ui,sans-serif;padding:8px 12px;border-radius:999px;background:#111;color:#fff;'
                'text-decoration:none;box-shadow:0 2px 8px rgba(0,0,0,.35);opacity:.88">← lawfare.site · {r}</a>'
                '<span data-pagefind-filter="tipo" style="display:none">{r}</span>'
            ).format(s=p["secao"], r=ROTULO[p["secao"]])
            doc, n = re.subn(r"<body([^>]*)>", lambda m: f"<body{m.group(1)} data-pagefind-body>{volta}", doc, count=1, flags=re.I)
            if not n:
                doc = volta + doc
            saida = PUBLIC / destino.lstrip("/") / "index.html"
            saida.parent.mkdir(parents=True, exist_ok=True)
            saida.write_text(doc, encoding="utf-8")
            ids = re.findall(r"""href=["']/evento/(\d+)["'#?]""", doc)
        else:
            raw = ler(fonte)
            fm = re.match(r"^---\s*\n(.*?)\n---\s*\n", raw, re.S)
            meta = {}
            if fm:
                for linha in fm.group(1).splitlines():
                    m = re.match(r"^([A-Za-z_]+):\s*(.*)$", linha)
                    if m:
                        meta[m.group(1)] = m.group(2).strip().strip('"').strip("'")
            corpo = raw[fm.end():] if fm else raw
            p["titulo"] = meta.get("title") or p["slug"]
            p["descricao"] = meta.get("description", "")
            m = re.match(r"(\d{4}-\d{2}-\d{2})-", fonte.name)
            p["data"] = m.group(1) if m else (meta.get("date", "")[:10] or p["data"])
            p["id_corpus"] = meta.get("id_corpus", "")
            saida = DADOS / "secoes" / p["secao"] / f"{p['slug']}.md"
            saida.parent.mkdir(parents=True, exist_ok=True)
            saida.write_text(corpo, encoding="utf-8")
            ids = []
            for alvo in re.findall(r"\]\(([^)\s]+)", corpo) + re.findall(r"""href=["']([^"']+)""", corpo):
                novo = resolver(url_legada, alvo, p["secao"], destino) or alvo
                m = re.match(r"/evento/(\d+)", novo)
                if m:
                    ids.append(m.group(1))
        for i in sorted({int(x) for x in ids}):
            citacoes[i].append({"url": destino, "titulo": p["titulo"], "secao": p["secao"]})

    # 4. PDFs and other documents listed in the table.
    for destino, fonte in arquivos_estaticos.items():
        saida = PUBLIC / destino.lstrip("/")
        saida.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fonte, saida)

    # 5. The series viewer reads X Articles from its own folder (fetch('./file.md')).
    if "/dragao-onca/viewer/" in paginas:
        pasta = TIMELINE / "odragaoeaonca" / "artigos"
        for f in pasta.iterdir():
            if f.is_file() and f.suffix.lower() in (".md", ".png", ".webp", ".jpg", ".jpeg") and "-old" not in f.stem:
                shutil.copy2(f, PUBLIC / "dragao-onca" / "viewer" / f.name)

    manifesto = sorted(paginas.values(), key=lambda p: (p["secao"], p["url"]))
    (DADOS / "secoes.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (DADOS / "mapa-legado.json").write_text(json.dumps(dict(sorted(mapa.items())), ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    (DADOS / "citacoes.json").write_text(
        json.dumps({str(k): v for k, v in sorted(citacoes.items())}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    por = defaultdict(lambda: defaultdict(int))
    for p in manifesto:
        por[p["secao"]][p["tipo"]] += 1
    print(json.dumps({
        "paginas": {s: dict(v) for s, v in por.items()},
        "arquivos": len(arquivos_estaticos),
        "fichas_citadas": len(citacoes),
        "enderecos_legados": len(mapa),
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
