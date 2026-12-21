// Tipos inferidos diretamente do JSON — zero manutenção manual
import type dataRaw from '../data/assuntos.json';

export type Evento = (typeof dataRaw)['assuntos'][number];

// Enums extraídos via auditoria do JSON real (18 categorias)
export type Categoria =
  | 'bancos'
  | 'crise-diplomatica'
  | 'decano'
  | 'dossie'
  | 'dragao-onca'
  | 'escandalos'
  | 'estudos'
  | 'extravagancia'
  | 'geral'
  | 'governo'
  | 'impunidade'
  | 'indecoro'
  | 'justica'
  | 'lawfare'
  | 'operacoes'
  | 'penduricalhos'
  | 'stf'
  | 'tse'
  | 'vazatoga';

export type Relevancia = 'alta' | 'media' | 'baixa';

// ─── Helpers ──────────────────────────────────────────────────────────────────

export function slugFromEvento(e: Evento): string {
  return String(e.id);
}

export function formatDate(iso: string): string {
  try {
    return new Date(iso).toLocaleDateString('pt-BR', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      timeZone: 'UTC',
    });
  } catch {
    return iso?.slice(0, 10) ?? '';
  }
}

const MONTHS_SHORT = ['JAN', 'FEV', 'MAR', 'ABR', 'MAI', 'JUN', 'JUL', 'AGO', 'SET', 'OUT', 'NOV', 'DEZ'];

export function formatKicker(iso: string): string {
  if (!iso || iso.length < 10) return 'ARQUIVO PÚBLICO';
  const month = Number(iso.slice(5, 7));
  const label = MONTHS_SHORT[month - 1];
  if (!label) return 'ARQUIVO PÚBLICO';
  return `${iso.slice(8, 10)} ${label} ${iso.slice(0, 4)}`;
}

export function formatDateShort(iso: string): string {
  try {
    return new Date(iso).toLocaleDateString('pt-BR', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      timeZone: 'UTC',
    });
  } catch {
    return iso?.slice(0, 10) ?? '';
  }
}

export function relevanciaColor(r: string): string {
  const map: Record<string, string> = {
    alta: '#ff4444',
    media: '#f59e0b',
    baixa: '#8a8880',
  };
  return map[r] ?? '#8a8880';
}

// Light ("Editorial") theme tones: the dark-theme tones above fall to 1.5–3.8:1 on
// white; these keep at least 4.6:1 on --bg2, --bg3 and on an 8–12% tint of themselves. Keyed by dark tone, since several categories share one.
const TOM_CLARO: Record<string, string> = {
  '#ff8800': '#af3a0b', '#ff4444': '#b91c1c', '#38bdf8': '#0369a1', '#22d3a8': '#0e6f67',
  '#818cf8': '#4338ca', '#fb923c': '#9a3412', '#f472b6': '#be185d', '#a78bfa': '#6d28d9',
  '#ff6b6b': '#be123c', '#e879f9': '#a21caf', '#34d399': '#047152', '#facc15': '#8e5606',
  '#ef4444': '#991b1b', '#60a5fa': '#1d4ed8', '#8a8880': '#57534e', '#f59e0b': '#a04a08',
};

/** Inline style with both tones; global.css picks --cat-color by theme. */
export function categoriaVars(cat: string): string {
  const escuro = categoriaColor(cat);
  return `--cat-escuro: ${escuro}; --cat-claro: ${TOM_CLARO[escuro] ?? escuro}`;
}

/** Same for relevance: global.css picks --rel-color by theme. */
export function relevanciaVars(r: string): string {
  const escuro = relevanciaColor(r);
  return `--rel-escuro: ${escuro}; --rel-claro: ${TOM_CLARO[escuro] ?? escuro}`;
}

const CATEGORIA_COR: Record<string, string> = {
    lawfare: '#ff4444',
    stf: '#818cf8',
    tse: '#818cf8',
    justica: '#818cf8',
    governo: '#f59e0b',
    escandalos: '#ff8800',
    impunidade: '#ff4444',
    indecoro: '#ff6b6b',
    operacoes: '#22d3a8',
    'crise-diplomatica': '#e879f9',
    bancos: '#34d399',
    dossie: '#fb923c',
    'dragao-onca': '#38bdf8',
    estudos: '#60a5fa',
    extravagancia: '#facc15',
    penduricalhos: '#a78bfa',
    decano: '#f472b6',
    vazatoga: '#ef4444',
    geral: '#8a8880',
};
const COR_PADRAO = '#8a8880';

export function categoriaColor(cat: string): string {
  return CATEGORIA_COR[cat] ?? COR_PADRAO;
}

/**
 * Stylesheet with both tones per category, for elements marked
 * data-cat="<categoria>" (served as /styles/categorias.css). Listing cards use
 * it instead of repeating categoriaVars() inline on every card.
 */
export function categoriaCss(): string {
  const regra = (seletor: string, escuro: string) =>
    `${seletor}{--cat-escuro:${escuro};--cat-claro:${TOM_CLARO[escuro] ?? escuro}}`;
  return [
    regra('[data-cat]', COR_PADRAO),
    ...Object.entries(CATEGORIA_COR).map(([cat, cor]) => regra(`[data-cat="${cat}"]`, cor)),
  ].join('\n') + '\n';
}

export function categoriaLabel(cat: string): string {
  const map: Record<string, string> = {
    lawfare: 'Lawfare',
    stf: 'STF',
    tse: 'TSE',
    justica: 'Justiça',
    governo: 'Governo',
    escandalos: 'Escândalos',
    impunidade: 'Impunidade',
    indecoro: 'Indecoro',
    operacoes: 'Operações',
    'crise-diplomatica': 'Crise Diplomática',
    bancos: 'Bancos',
    dossie: 'Dossiê',
    'dragao-onca': 'O Dragão e a Onça',
    estudos: 'Estudos',
    extravagancia: 'Extravagância',
    penduricalhos: 'Penduricalhos',
    decano: 'Decano',
    vazatoga: 'Vaza Toga',
    geral: 'Geral',
  };
  return map[cat] ?? cat;
}

export function getExcerpt(descricao: string, maxLen = 160): string {
  if (!descricao || descricao === 'N/A') return '';
  return descricao.length > maxLen
    ? descricao.slice(0, maxLen).trimEnd() + '…'
    : descricao;
}
