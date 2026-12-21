#!/usr/bin/env python3
"""Reconcilia o Astro com o lawfare-timeline. O timeline é o dono dos ids e do conteúdo.

Para cada id do timeline, a ficha do site passa a ser a do timeline (todos os
campos), com duas exceções:
  - descricao: se a do timeline estiver vazia ou estragada e a do site estiver
    boa, fica a do site;
  - tags locais: as de src/data/tags-locais.json são acrescentadas.

Fichas do site que não estão no timeline:
  - duplicata marcada no timeline (meta.duplicata_de) ou fundida em outra
    (registro de fusão): sai do site e o id antigo redireciona para a canônica;
  - removida do timeline (registro de remoção): sai do site;
  - achada no timeline com outro id: sai do id antigo, que redireciona para o novo;
  - sem par: fica no site e é listada como órfã.

Proteção: se o id existe nos dois lados com título diferente, a ficha do site
não aparece em outro id do timeline e não há registro de fusão, o sync para
sem gravar (é o sinal de colisão de ids no timeline).

Uso:
  python scripts/sync-from-timeline.py --dry-run
  python scripts/sync-from-timeline.py
  LAWFARE_TIMELINE=D:/outro/caminho python scripts/sync-from-timeline.py
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ASTRO = Path(__file__).resolve().parents[1]
TIMELINE = Path(os.environ.get("LAWFARE_TIMELINE") or ASTRO.parent / "lawfare-timeline")
ROOT_FULL = ASTRO / "lawfare-full.json"
ID_CHANGES = ASTRO / "src" / "data" / "id-changes.json"
REDIRECTS = ASTRO / "src" / "data" / "redirects.json"
REMOVIDAS = ASTRO / "src" / "data" / "removidas.json"
TAGS_LOCAIS = ASTRO / "src" / "data" / "tags-locais.json"
# Definição dos qualificadores (P, D, G, ev-*): lida pela página /qualificadores
METHODOLOGY = ASTRO / "src" / "data" / "METHODOLOGY.md"
# Registros do timeline sobre fichas retiradas do corpus
REGISTROS_TIMELINE = [
    "_data/classificacao-padroes/indecoro-fusao-2026-11-30.json",
    "_data/classificacao-padroes/dossie-pendentes-2026-11-30.json",
    "_data/classificacao-padroes/stubs-removidos-2026-11-30.json",
    "_data/classificacao-padroes/geral-reflexao-removida-2026-11-30.json",
    "_data/classificacao-padroes/lawfare-pendentes-2026-11-30.json",
    "_data/classificacao-padroes/indecoro-fontes-2026-12-16.json",
]
# Recorte do acervo: textos de 1855/1900 não são eventos.
DATA_MINIMA = "1979-01-01"

KEEP_EXTRA = [
    "fontes_verificadas",
    "connections",
    "lacuna_investigativa",
    "analise",
    "padroes_ativados",
    "padroes_sistemicos",
    "slug",
]

CAT_MAP = {
    "crime-organizado-transnacional": "operacoes",
    None: "estudos",
    "": "estudos",
}


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return [x for x in value if x not in (None, "")]
    if isinstance(value, str) and value.strip() and value != "N/A":
        return [value.strip()]
    return []


def year_of(entry: dict) -> int:
    raw = str(entry.get("data_evento") or "")
    try:
        y = int(raw[:4])
        return y if y >= 1 else 1
    except ValueError:
        return 1


def bad_descricao(value) -> bool:
    return not isinstance(value, str) or value.strip() in ("", ">", "|", ">-", "|-", ">+", "|+")


def normalize(entry: dict) -> dict | None:
    titulo = (entry.get("titulo") or "").strip()
    if not titulo:
        return None
    data_evento = (entry.get("data_evento") or "").strip()
    if not data_evento:
        data_evento = (entry.get("data_registro") or "")[:10]
    if not data_evento or data_evento.startswith("0001"):
        return None

    categoria = entry.get("categoria")
    categoria = CAT_MAP.get(categoria, categoria) or "estudos"

    descricao = (entry.get("descricao") or "").strip()
    if bad_descricao(descricao):
        descricao = (
            entry.get("observacao_analitica")
            or entry.get("analise")
            or entry.get("evidencia_primaria")
            or ""
        )
        if isinstance(descricao, list):
            descricao = " ".join(str(x) for x in descricao)

    tags = list(dict.fromkeys(as_list(entry.get("tags"))))
    if not tags:
        tags = as_list(entry.get("padroes_ativados"))
    if categoria and categoria not in tags:
        tags = [categoria] + tags

    pessoas = as_list(entry.get("pessoas_envolvidas"))
    if not pessoas:
        atores = entry.get("atores") or []
        if isinstance(atores, list):
            for item in atores:
                if isinstance(item, dict):
                    nome = item.get("nome") or item.get("pessoa")
                    if nome:
                        pessoas.append(str(nome))
                elif item:
                    pessoas.append(str(item))

    fontes = as_list(entry.get("fontes"))
    if not fontes:
        ev = entry.get("evidencia_primaria")
        if isinstance(ev, str) and ev.startswith("http"):
            fontes = [ev]
        elif isinstance(ev, list):
            fontes = [str(x) for x in ev if str(x).startswith("http")]

    data_iso = entry.get("data_iso") or ""
    if not data_iso or data_iso.startswith("T"):
        data_iso = f"{data_evento}T12:00:00.000Z"

    out = {
        "titulo": titulo,
        "data_evento": data_evento,
        "data_iso": data_iso,
        "categoria": categoria,
        "tags": tags or [categoria],
        "descricao": descricao or "",
        "relevancia": entry.get("relevancia") or "media",
        "impacto_diplomatico": entry.get("impacto_diplomatico") or "N/A",
        "tipo_escandalo": entry.get("tipo_escandalo") or "N/A",
        "fontes": fontes or ["N/A"],
        "pessoas_envolvidas": pessoas,
        "instituicoes_envolvidas": as_list(entry.get("instituicoes_envolvidas")),
        "pais": entry.get("pais") or "Brasil",
        "valor_envolvido": entry.get("valor_envolvido") or "N/A",
        "prioridade": entry.get("prioridade") if isinstance(entry.get("prioridade"), int) else 2,
        "fonte_arquivo": entry.get("fonte_arquivo") or "N/A",
        "id": entry["id"],
    }
    for key in KEEP_EXTRA:
        if entry.get(key) not in (None, "", [], {}):
            out[key] = entry[key]
    return out


def sync_post(fonte: str) -> str | None:
    """Copia o .md do timeline para public/ quando falta ou mudou."""
    if not fonte or fonte in ("N/A", ""):
        return None
    rel = fonte.replace("\\", "/").lstrip("/")
    src = TIMELINE / rel
    dst = ASTRO / "public" / rel
    if not src.is_file():
        return None
    if dst.is_file() and dst.read_bytes() == src.read_bytes():
        return None
    status = "atualizado" if dst.is_file() else "novo"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return status


def prune_posts(fichas: list[dict]) -> int:
    """Remove from public/_posts every file no ficha cites as fonte_arquivo:
    copies left behind when the timeline renames a post, posts that never
    became fichas and stray scripts. Only fonte_arquivo files are served."""
    citados = {
        str(e.get("fonte_arquivo") or "").replace("\\", "/").lstrip("/").lower() for e in fichas
    }
    raiz = ASTRO / "public" / "_posts"
    removidos = 0
    for f in sorted(raiz.rglob("*")):
        if f.is_file() and f.relative_to(ASTRO / "public").as_posix().lower() not in citados:
            f.unlink()
            removidos += 1
    for d in sorted((d for d in raiz.rglob("*") if d.is_dir()), key=lambda d: len(d.parts), reverse=True):
        if not any(d.iterdir()):
            d.rmdir()
    return removidos


def sync_methodology() -> str | None:
    """Copia o METHODOLOGY.md do timeline quando falta ou mudou."""
    src = TIMELINE / "METHODOLOGY.md"
    if not src.is_file():
        return None
    if METHODOLOGY.is_file() and METHODOLOGY.read_bytes() == src.read_bytes():
        return None
    status = "atualizado" if METHODOLOGY.is_file() else "novo"
    shutil.copy2(src, METHODOLOGY)
    return status


def rebuild_year_files(assuntos: list[dict], meta: dict) -> dict:
    by_year: dict[int, list] = defaultdict(list)
    for item in assuntos:
        by_year[year_of(item)].append(item)

    data_dir = ASTRO / "data"
    for old in data_dir.glob("lawfare-[0-9][0-9][0-9][0-9].json"):
        if int(old.stem[-4:]) not in by_year:
            old.unlink()
    years_index = []
    for year in sorted(by_year):
        chunk = by_year[year]
        name = f"lawfare-{year:04d}.json"
        dump(
            data_dir / name,
            {
                "total": len(chunk),
                "data_extração": meta["data_extração"],
                "periodo": meta["periodo"],
                "fonte_original": meta["fonte_original"],
                "nota": meta.get("nota", ""),
                "ano": year,
                "assuntos": chunk,
            },
        )
        years_index.append({"ano": year, "total": len(chunk), "arquivo": name})
    return {
        "gerado_em": meta["data_extração"],
        "fonte_original": meta["fonte_original"],
        "total_eventos": len(assuntos),
        "total_verificado": len(assuntos),
        "anos": years_index,
    }


def fonte_key(entry: dict) -> str:
    raw = str(entry.get("fonte_arquivo") or "").replace("\\", "/").strip("/").lower()
    return "" if raw in ("", "n/a") else raw


def plain_title(entry: dict) -> str:
    titulo = unicodedata.normalize("NFKD", str(entry.get("titulo") or ""))
    titulo = titulo.encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", titulo)[:60]


def titulo_key(entry: dict) -> tuple[str, str]:
    return (str(entry.get("data_evento") or "")[:10], plain_title(entry))


def fonte_sem_data(entry: dict) -> str:
    """Post path without the Jekyll date prefix: a date fix renames the file but keeps the post."""
    return re.sub(r"(^|/)\d{4}-\d{2}-\d{2}-", r"\1", fonte_key(entry))


def same_ficha(a: dict, b: dict) -> bool:
    """Mesma ficha: mesmo arquivo (mesmo com a data do nome corrigida) ou mesmo título."""
    if fonte_key(a) and fonte_sem_data(a) == fonte_sem_data(b):
        return True
    return bool(plain_title(a)) and plain_title(a) == plain_title(b)


def build_lookup(entries: list[dict]):
    by_fonte: dict[str, list[int]] = defaultdict(list)
    by_titulo: dict[tuple[str, str], list[int]] = defaultdict(list)
    by_plain: dict[str, list[int]] = defaultdict(list)
    for e in entries:
        if fonte_key(e):
            by_fonte[fonte_key(e)].append(e["id"])
        by_titulo[titulo_key(e)].append(e["id"])
        by_plain[plain_title(e)].append(e["id"])

    def find(entry: dict) -> int | None:
        """Id da mesma ficha no timeline, só quando o casamento é inequívoco."""
        for hits in (
            by_fonte.get(fonte_key(entry), []) if fonte_key(entry) else [],
            by_titulo.get(titulo_key(entry), []),
            by_plain.get(plain_title(entry), []),
        ):
            if len(hits) == 1:
                return hits[0]
        return None

    return find


def duplicata_de(motivo) -> int | None:
    """Ficha that stayed, when a removal registry says the entry was a duplicate:
    "Duplicata com data errada da id 662." """
    m = re.search(r"duplicata[^.]*\bid (\d+)", str(motivo or ""), re.I)
    return int(m.group(1)) if m else None


def load_registros() -> tuple[dict[int, int], dict[int, dict]]:
    """Fusões (id removido -> id que ficou) e remoções registradas no timeline."""
    fusoes: dict[int, int] = {}
    removidas: dict[int, dict] = {}
    for rel in REGISTROS_TIMELINE:
        path = TIMELINE / rel
        if not path.is_file():
            print(f"  aviso: registro ausente no timeline: {rel}")
            continue
        data = load(path)
        nome = path.stem
        if isinstance(data, list):  # lista simples de fichas removidas (stubs)
            for item in data:
                if isinstance(item, dict) and isinstance(item.get("id"), int):
                    removidas[item["id"]] = {"registro_timeline": nome, "motivo": item.get("motivo")}
            continue
        stack = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                for f in node.get("fusoes") or []:
                    fusoes[int(f["removida"])] = int(f["fundida_em"])
                for r in node.get("removidas") or []:
                    if isinstance(r, dict) and isinstance(r.get("id"), int):
                        removidas[r["id"]] = {"registro_timeline": nome, "motivo": r.get("motivo")}
                stack.extend(v for v in node.values() if isinstance(v, (dict, list)))
            elif isinstance(node, list):
                stack.extend(v for v in node if isinstance(v, (dict, list)))
    return fusoes, removidas


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="só mostra o relatório")
    args = parser.parse_args()

    src = load(TIMELINE / "_data" / "lawfare.json")
    dst_path = ASTRO / "src" / "data" / "assuntos.json"
    dst = load(dst_path)
    site = {e["id"]: e for e in dst["assuntos"] if isinstance(e.get("id"), int)}
    tags_locais = (
        {k: v for k, v in load(TAGS_LOCAIS).items() if not k.startswith("_")} if TAGS_LOCAIS.is_file() else {}
    )
    fusoes, removidas_reg = load_registros()
    fusao_destinos = set(fusoes.values())

    timeline: dict[int, dict] = {}
    duplicatas: dict[int, int] = {}
    skipped = []
    for raw in src["assuntos"]:
        eid = raw.get("id")
        if not isinstance(eid, int):
            continue
        canon = (raw.get("meta") or {}).get("duplicata_de")
        if canon:
            duplicatas[eid] = int(canon)
            continue
        norm = normalize(raw)
        if not norm or norm["data_evento"] < DATA_MINIMA:
            skipped.append(eid)
            continue
        timeline[eid] = norm
    find_in_timeline = build_lookup(list(timeline.values()))

    # 1. Fichas do timeline: o timeline prevalece
    final: dict[int, dict] = {}
    added, updated, unchanged, desc_site = [], [], [], []
    title_changed, lost = [], []
    for eid, ficha in timeline.items():
        local = site.get(eid)
        if local is not None and not same_ficha(local, ficha):
            elsewhere = find_in_timeline(local)
            if (elsewhere is None or elsewhere == eid) and eid not in fusao_destinos:
                lost.append((eid, local["titulo"], ficha["titulo"]))
            else:
                title_changed.append((eid, local["titulo"], ficha["titulo"]))
        if local is not None and bad_descricao(ficha["descricao"]) and not bad_descricao(local.get("descricao")):
            ficha["descricao"] = local["descricao"]
            desc_site.append(eid)
        if bad_descricao(ficha["descricao"]):
            ficha["descricao"] = ficha["titulo"]
        for tag, ids in tags_locais.items():
            if eid in ids and tag not in ficha["tags"]:
                ficha["tags"].append(tag)
        final[eid] = ficha
        if local is None:
            added.append(eid)
        elif local != ficha:
            updated.append(eid)
        else:
            unchanged.append(eid)

    # 2. Fichas que só o site tem
    today = date.today().isoformat()
    id_changes = load(ID_CHANGES) if ID_CHANGES.is_file() else {}
    redirects = {int(k): v for k, v in load(REDIRECTS).items()} if REDIRECTS.is_file() else {}
    removidas = {int(k): v for k, v in load(REMOVIDAS).items()} if REMOVIDAS.is_file() else {}
    gone_dup, gone_fusao, gone_removida, moved, orphans = [], [], [], [], []
    for eid, local in site.items():
        if eid in final:
            continue
        resumo = {"titulo": local["titulo"], "data_evento": local.get("data_evento"), "retirada_em": today}
        if eid in duplicatas and duplicatas[eid] in final:
            redirects[eid] = {"novo_id": duplicatas[eid], "motivo": "duplicata", **resumo}
            gone_dup.append(eid)
        elif eid in fusoes and fusoes[eid] in final:
            redirects[eid] = {"novo_id": fusoes[eid], "motivo": "fusao", **resumo}
            gone_fusao.append(eid)
        elif eid in removidas_reg and duplicata_de(removidas_reg[eid].get("motivo")) in final:
            redirects[eid] = {"novo_id": duplicata_de(removidas_reg[eid]["motivo"]), "motivo": "duplicata", **resumo}
            gone_dup.append(eid)
        elif eid in removidas_reg:
            reg = removidas_reg[eid]
            removidas[eid] = {"registro_timeline": reg["registro_timeline"], **resumo}
            if reg.get("motivo"):
                removidas[eid]["motivo"] = reg["motivo"]
            gone_removida.append(eid)
        else:
            novo_id = find_in_timeline(local)
            if novo_id is not None:
                redirects[eid] = {"novo_id": novo_id, "motivo": "id_alterado", **resumo}
                moved.append((eid, novo_id, local["titulo"]))
            else:
                final[eid] = local
                orphans.append(eid)
                print(f"  aviso: #{eid} '{local['titulo'][:60]}' só existe no site (órfã mantida)")
    for eid in final:
        redirects.pop(eid, None)
        removidas.pop(eid, None)
    # Fichas removed in earlier syncs: a duplicate becomes a redirect to the
    # ficha that stayed; the others keep the reason shown on the 410 page.
    for eid, r in list(removidas.items()):
        motivo = r.get("motivo") or (removidas_reg.get(eid) or {}).get("motivo")
        alvo = duplicata_de(motivo)
        if alvo in final:
            resumo = {k: r[k] for k in ("titulo", "data_evento", "retirada_em") if k in r}
            redirects[eid] = {"novo_id": alvo, "motivo": "duplicata", **resumo}
            del removidas[eid]
        elif motivo and not r.get("motivo"):
            r["motivo"] = motivo

    for eid, antes, depois in title_changed:
        print(f"  título mudou #{eid}: '{antes[:50]}' -> '{depois[:50]}'")
    for old_id, new_id, titulo in sorted(moved):
        print(f"  #{old_id} -> #{new_id}  {titulo[:70]}")
    for eid, antes, depois in lost:
        print(f"  ERRO: #{eid} no site é '{antes[:50]}', no timeline é '{depois[:50]}', e a ficha do site não está em outro id")

    merged = sorted(final.values(), key=lambda e: (str(e.get("data_evento") or ""), e.get("id") or 0))
    cats = Counter(e["categoria"] for e in merged)
    print(
        f"site_antes {len(site)} timeline_eventos {len(timeline)} "
        f"duplicatas_no_timeline {len(duplicatas)} fora_do_recorte {len(skipped)}"
    )
    print(f"adicionadas {len(added)} atualizadas {len(updated)} iguais {len(unchanged)}")
    print(f"saem_por_duplicata {gone_dup}")
    print(f"saem_por_fusao {gone_fusao}")
    print(f"saem_removidas_no_timeline {gone_removida}")
    print(f"movidas {len(moved)} orfas_mantidas {orphans}")
    print(f"descricao_do_site_mantida {len(desc_site)} titulos_alterados {len(title_changed)}")
    print(f"site_depois {len(merged)}")
    if lost:
        raise SystemExit(f"{len(lost)} fichas do site seriam perdidas: verifique colisão de ids no timeline antes do sync")
    if args.dry_run:
        print("simulação: nada gravado")
        return

    posts = Counter()
    for item in merged:
        status = sync_post(item.get("fonte_arquivo", ""))
        if status:
            posts[status] += 1
    posts["removido"] = prune_posts(merged)

    datas = [e.get("data_evento") for e in merged if e.get("data_evento")]
    meta = {
        "total": len(merged),
        "data_extração": today,
        "periodo": f"{min(datas)} a {max(datas)}" if datas else "",
        "fonte_original": "lawfare-timeline/_data/lawfare.json",
        "nota": (
            f"Sync do lawfare-timeline em {today}: +{len(added)} fichas, {len(updated)} atualizadas, "
            f"{len(gone_dup) + len(gone_fusao) + len(moved)} redirecionadas, {len(gone_removida)} removidas."
        ),
    }
    payload = {**meta, "assuntos": merged}
    dump(dst_path, payload)
    dump(ASTRO / "data" / "lawfare-full.json", payload)
    dump(ROOT_FULL, payload)
    dump(ASTRO / "data" / "index.json", rebuild_year_files(merged, meta))
    dump(ID_CHANGES, dict(sorted(id_changes.items(), key=lambda kv: int(kv[0]))))
    dump(REDIRECTS, {str(k): v for k, v in sorted(redirects.items())})
    dump(REMOVIDAS, {str(k): v for k, v in sorted(removidas.items())})
    print(f"posts_md {dict(posts)}")
    print(f"methodology {sync_methodology() or 'sem mudança'}")
    print("categorias", dict(cats))


if __name__ == "__main__":
    main()
