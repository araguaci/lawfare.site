import data from '../data/assuntos.json';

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
export function reescreverLinksPosts(html: string): string {
  return html.replace(
    /href="\/posts\/([^"#?/]*)(\/?(?:[?#][^"]*)?)"/g,
    (_, slug: string, resto: string) => {
      const id = idPorSlug.get(decodificar(slug));
      return id ? `href="/evento/${id}"` : `href="${TIMELINE_URL}/posts/${slug}${resto}"`;
    }
  );
}

/**
 * Demais links internos do timeline: `/timeline/<id>/` é a ficha de mesmo id, e as
 * páginas de PAGINAS_TIMELINE só existem lá.
 */
export function reescreverLinksPaginas(html: string): string {
  return html
    .replace(/href="\/timeline\/(\d+)\/?"/g, (link, id: string) =>
      ids.has(Number(id)) ? `href="/evento/${id}"` : link
    )
    .replace(/href="\/([^"#?]+)([?#][^"]*)?"/g, (link, pagina: string, resto = '') =>
      PAGINAS_TIMELINE.includes(pagina) ? `href="${TIMELINE_URL}/${pagina}${resto}"` : link
    );
}
