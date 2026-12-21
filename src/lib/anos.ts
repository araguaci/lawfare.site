import data from '../data/assuntos.json';

// The legacy Jekyll site published one archive per year from 2003 on and a
// single archive for everything before it. Keep the same URLs.
export const PRIMEIRO_ANO_PROPRIO = 2003;
export const SLUG_ANTIGOS = 'ate-2002';

type Assunto = (typeof data.assuntos)[number];

export interface Arquivo {
  slug: string;
  rotulo: string;
  eventos: Assunto[];
}

export function slugDoAno(dataEvento: string): string | null {
  const ano = Number((dataEvento || '').slice(0, 4));
  if (!Number.isFinite(ano) || ano < 1000) return null;
  return ano < PRIMEIRO_ANO_PROPRIO ? SLUG_ANTIGOS : String(ano);
}

export function rotuloDoSlug(slug: string): string {
  return slug === SLUG_ANTIGOS ? `Até ${PRIMEIRO_ANO_PROPRIO - 1}` : slug;
}

/** Archives in chronological order, events in chronological order inside each. */
export function arquivosPorAno(): Arquivo[] {
  const grupos = new Map<string, Assunto[]>();
  for (const e of data.assuntos) {
    const slug = slugDoAno(e.data_evento);
    if (!slug) continue;
    if (!grupos.has(slug)) grupos.set(slug, []);
    grupos.get(slug)!.push(e);
  }
  const ordem = (s: string) => (s === SLUG_ANTIGOS ? 0 : Number(s));
  return [...grupos.entries()]
    .sort((a, b) => ordem(a[0]) - ordem(b[0]))
    .map(([slug, eventos]) => ({
      slug,
      rotulo: rotuloDoSlug(slug),
      eventos: eventos.sort(
        (a, b) => a.data_evento.localeCompare(b.data_evento) || a.id - b.id,
      ),
    }));
}
