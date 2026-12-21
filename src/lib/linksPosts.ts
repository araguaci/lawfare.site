import data from '../data/assuntos.json';
import mapaLegado from '../data/mapa-legado.json';
import { tagRegistry } from '../data/tagRegistry';
import { slugifyTag } from './tagRegistry';

const TIMELINE_URL = 'https://lawfare-timeline.vercel.app';

/** Nome do arquivo sem pasta, extensão e data: é o slug usado pelo timeline em `/posts/<slug>/`. */
function slugs(fonte: string): string[] {
  const nome = fonte.replace(/\\/g, '/').split('/').pop()?.replace(/\.md$/, '') ?? '';
  return [...new Set([nome, nome.replace(/^\d{4}-\d{2}-\d{2}-/, '')])].filter(Boolean);
}

/** Páginas do timeline citadas nas fichas e que não existem neste site. */
const PAGINAS_TIMELINE = [
  'padroes-sistemicos.html',
  'mare-liberum.html',
  'bancos/',
  'categories/vazatoga/',
  'crise-diplomatica/',
  'decano/',
  'dossie/',
  'escandalos/',
  'extravagancia/',
  'impunidade/',
  'indecoro/',
  'inq4781.html',
  'justica/',
  'lawfare/',
  'operacoes/',
  'penduricalhos/',
  'stf/',
  'tse/',
];

const ids = new Set(data.assuntos.map(({ id }) => Number(id)));

/** slug → id da ficha; null quando duas fichas têm o mesmo slug. */
const idPorSlug = new Map<string, number | null>();
for (const { id, fonte_arquivo } of data.assuntos as { id: number; fonte_arquivo?: string }[]) {
  for (const slug of slugs(fonte_arquivo ?? '')) {
    idPorSlug.set(slug, idPorSlug.has(slug) && idPorSlug.get(slug) !== id ? null : id);
  }
}

function decodificar(slug: string): string {
  try {
    return decodeURIComponent(slug);
  } catch {
    return slug;
  }
}

/**
 * O markdown vem do timeline, onde as fichas ficam em `/posts/<slug>/`. Aqui elas
 * ficam em `/evento/<id>`. O que não tem ficha única neste site (estudos, slug
 * repetido) aponta para a página original no timeline.
 */
function reescreverLinksPosts(html: string): string {
  return html.replace(
    /href="\/posts\/([^"#?/]*)(\/?(?:[?#][^"]*)?)"/g,
    (_, slug: string, resto: string) => {
      const id = idPorSlug.get(decodificar(slug));
      return id ? `href="/evento/${id}"` : `href="${TIMELINE_URL}/posts/${slug}${resto}"`;
    }
  );
}

/**
 * Demais links internos do timeline: `/timeline/<id>/` e `/timeline/entries/<id>` são a ficha de mesmo id, e as
 * páginas de PAGINAS_TIMELINE só existem lá.
 */
function reescreverLinksPaginas(html: string): string {
  return html
    .replace(/href="\/timeline\/(?:entries\/)?(\d+)\/?"/g, (link, id: string) =>
      ids.has(Number(id)) ? `href="/evento/${id}"` : link
    )
    .replace(/href="\/([^"#?]+)([?#][^"]*)?"/g, (link, pagina: string, resto = '') =>
      PAGINAS_TIMELINE.includes(pagina) ? `href="${TIMELINE_URL}/${pagina}${resto}"` : link
    );
}

/** `/tags/<tag>/` do timeline é `/tag/<slug>/1` aqui. Tag sem página vai para o índice. */
function reescreverLinksTags(html: string): string {
  return html.replace(/href="\/tags\/([^"#?/]+)\/?"/g, (_, tag: string) => {
    const slug = slugifyTag(decodificar(tag));
    return tagRegistry.slugToTag.has(slug) ? `href="/tag/${slug}/1"` : 'href="/tags"';
  });
}

/** As imagens das fichas (`/assets/img/...`) ficam hospedadas no timeline. */
function reescreverImagens(html: string): string {
  return html.replace(/src="\/?assets\/img\//g, `loading="lazy" src="${TIMELINE_URL}/assets/img/`);
}

/**
 * Links que não são endereço (nem URL, nem caminho, nem âncora): aproveita a URL que
 * houver dentro deles, completa `https.www.` e, se só houver o nome do veículo
 * (`[BBC](BBC)`), deixa o texto sem link.
 */
function corrigirLinksInvalidos(html: string): string {
  return html.replace(
    /<a href="(?![a-z][a-z0-9+.-]*:|[/#?.])([^"]*)"([^>]*)>([\s\S]*?)<\/a>/gi,
    (_, href: string, atributos: string, texto: string) => {
      const url =
        href.match(/https?:\/\/[^\s)]+/)?.[0] ??
        (href.startsWith('https.www.') ? href.replace('https.', 'https://') : null);
      return url ? `<a href="${url}"${atributos}>${texto}</a>` : texto;
    }
  );
}

const MAPA_LEGADO = mapaLegado as Record<string, string>;
const HOSTS_LEGADOS: Record<string, string> = {
  'lawfare-timeline.vercel.app': '',
  'odragaoeaonca.vercel.app': '/odragaoeaonca',
};

/** Same normalization as `chave()` in scripts/importar-secoes.py. */
function chaveLegada(caminho: string): string {
  let p = decodificar(caminho);
  if (!p.startsWith('/')) p = `/${p}`;
  if (p.endsWith('/index.html')) p = p.slice(0, -'index.html'.length);
  if (!p.endsWith('/') && !/\.[a-z0-9]{1,5}$/i.test(p)) p += '/';
  return p.toLowerCase();
}

/**
 * Legacy addresses that now have a page here (studies, the series, year
 * archives…), from src/data/mapa-legado.json. Runs last, so it also catches
 * what the other steps sent back to the timeline. Targets that are only the
 * home page are left alone: the original page says more.
 */
function reescreverLegado(html: string): string {
  return html.replace(
    /href="(?:https?:\/\/([^/"]+))?(\/[^"#?]*)([?#][^"]*)?"/g,
    (link, host: string | undefined, caminho: string, resto = '') => {
      const prefixo = host === undefined ? '' : HOSTS_LEGADOS[host.toLowerCase()];
      if (prefixo === undefined) return link;
      const alvo = MAPA_LEGADO[chaveLegada(prefixo + caminho)];
      return alvo && alvo !== '/' ? `href="${alvo}${resto}"` : link;
    }
  );
}

/** Absolute legacy URL → its page on this site, when there is one (else the URL itself). */
export function enderecoAtual(url: string): string {
  const m = url.match(/^https?:\/\/([^/]+)(\/[^#?]*)?([?#].*)?$/);
  if (!m) return url;
  const prefixo = HOSTS_LEGADOS[m[1].toLowerCase()];
  if (prefixo === undefined) return url;
  const alvo = MAPA_LEGADO[chaveLegada(prefixo + (m[2] ?? '/'))];
  return alvo && alvo !== '/' ? `https://www.lawfare.site${alvo}${m[3] ?? ''}` : url;
}

/** Ajusta para este site todos os endereços herdados do timeline. */
export function reescreverEnderecos(html: string): string {
  return [
    reescreverLinksPosts,
    reescreverLinksPaginas,
    reescreverLinksTags,
    reescreverLegado,
    reescreverImagens,
    corrigirLinksInvalidos,
  ].reduce((saida, ajustar) => ajustar(saida), html);
}
