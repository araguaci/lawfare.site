import { readFile } from 'node:fs/promises';
import path from 'node:path';
import secoes from '../data/secoes.json';
import citacoes from '../data/citacoes.json';
import { renderMarkdown } from './loadFonteMarkdown';

export type Secao = 'estudos' | 'dragao-onca';

export interface PaginaSecao {
  secao: Secao;
  slug: string;
  url: string;
  /** post: Markdown rendered here; pagina: legacy HTML copied to public/. */
  tipo: 'post' | 'pagina';
  fonte: string;
  urls_antigas: string[];
  titulo: string;
  descricao: string;
  data: string;
  id_corpus?: string;
}

export const SECAO_ROTULO: Record<Secao, string> = {
  estudos: 'Estudos',
  'dragao-onca': 'O Dragão e a Onça',
};

const todas = secoes as PaginaSecao[];

export function paginasDa(secao: Secao): PaginaSecao[] {
  return todas.filter((p) => p.secao === secao);
}

/** Pages of both sections that cite a ficha. */
export function citacoesDe(id: number | string): { url: string; titulo: string; secao: Secao }[] {
  return (citacoes as Record<string, { url: string; titulo: string; secao: Secao }[]>)[String(id)] ?? [];
}

/** Title without the corpus code prefix ("T-210 · …"). */
export function tituloLimpo(p: PaginaSecao): string {
  return p.titulo.replace(/^T-\d+\s*·\s*/, '');
}

export async function renderPost(p: PaginaSecao): Promise<string> {
  const raw = await readFile(path.join(process.cwd(), 'src', 'data', 'secoes', p.secao, `${p.slug}.md`), 'utf-8');
  const corpo = raw
    // Chirpy's table-of-contents stub ("- &nbsp;" + {:toc}) and the H1 that repeats the title.
    .replace(/^-\s*&nbsp;\s*$/m, '')
    .replace(/^\{:[^\n]*\}\s*$/gm, '')
    .replace(/^\s*#\s+[^\n]*\n/, '');
  return renderMarkdown(corpo);
}

export function formatarData(iso: string): string {
  if (!/^\d{4}-\d{2}-\d{2}/.test(iso)) return '';
  const [a, m, d] = iso.slice(0, 10).split('-');
  return `${d}/${m}/${a}`;
}
