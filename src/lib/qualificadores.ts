// Qualifiers (P, D, G, ev-*) parsed from METHODOLOGY.md, copied from
// lawfare-timeline by scripts/sync-from-timeline.py. The methodology is the
// source of truth: when it changes, the next sync + build updates the page.
import methodology from '../data/METHODOLOGY.md?raw';

export type Grupo = 'padrao' | 'candidato' | 'dimensao' | 'gravidade' | 'evidencia' | 'classificacao';

export type Qualificador = {
  codigo: string; // as it appears in the tags: P04b, P13-C, D05, G2, ev-confirmed
  nome: string;
  descricao: string; // inline markdown
  grupo: Grupo;
  extra?: string; // gravidade: score range; candidato: instances
};

export type CriterioGravidade = { criterio: string; notas: [string, string, string] };

const lines = methodology.split(/\r?\n/);

function cells(line: string): string[] {
  return line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(c => c.trim());
}

const plain = (s: string) => s.replace(/\*\*|`/g, '').trim();

/** Table rows (cells) of the first table after the line matching `start`. */
function tableAfter(start: RegExp): string[][] {
  const i = lines.findIndex(l => start.test(l));
  if (i < 0) return [];
  const rows: string[][] = [];
  let inTable = false;
  for (const line of lines.slice(i + 1)) {
    if (line.trim().startsWith('|')) {
      inTable = true;
      if (!/^\|\s*-/.test(line.trim())) rows.push(cells(line));
    } else if (inTable) break;
  }
  return rows.slice(1); // drop header
}

/** Bullets `- \`code\` — text` after the line matching `start`, until a blank-separated paragraph. */
function bulletsAfter(start: RegExp): [string, string][] {
  const i = lines.findIndex(l => start.test(l));
  if (i < 0) return [];
  const out: [string, string][] = [];
  for (const line of lines.slice(i + 1)) {
    const m = line.match(/^-\s+`([^`]+)`\s+—\s+(.+)$/);
    if (m) out.push([m[1], m[2]]);
    else if (out.length && line.trim() === '') break;
  }
  return out;
}

/** Paragraph that starts with `inicio`; a bold lead-in (**Regra:**) is dropped unless keepLead. */
export function paragrafo(inicio: string, keepLead = false): string {
  const line = lines.find(l => l.startsWith(inicio) || l.startsWith(`**${inicio}`)) ?? '';
  return keepLead ? line : line.replace(/^\*\*[^*]+\*\*\s*/, '');
}

const padroes: Qualificador[] = tableAfter(/^## 7b\./).map(([c, nome, desc]) => ({
  codigo: plain(c), nome: plain(nome), descricao: desc, grupo: 'padrao',
}));

// Sub-variants defined inside a pattern row, e.g. "Subvariante **P12-B (Paywall Eleitoral)**"
for (const p of [...padroes]) {
  for (const m of p.descricao.matchAll(/\*\*(P\d{2}-[A-Z])\s*\(([^)]+)\)\*\*/g)) {
    if (padroes.some(q => q.codigo === m[1])) continue;
    padroes.push({
      codigo: m[1], nome: m[2].trim(), grupo: 'padrao',
      descricao: `Subvariante de ${p.codigo} (${p.nome}). ${p.descricao}`,
    });
  }
}
padroes.sort((a, b) => a.codigo.localeCompare(b.codigo, 'en', { numeric: true }));

const candidatos: Qualificador[] = tableAfter(/^\*\*Candidatos a subpadrão/)
  .filter(([c]) => /^P\d/.test(plain(c)))
  .map(([c, mec, inst]) => ({
    codigo: plain(c), nome: 'Candidato a subpadrão', descricao: mec, grupo: 'candidato', extra: inst,
  }));

const dimensoes: Qualificador[] = tableAfter(/^### Dimensões/).map(([c, nome, desc]) => ({
  codigo: plain(c), nome: plain(nome), descricao: desc, grupo: 'dimensao',
}));

/** Rows of the table whose header line matches `header`. */
function tableAt(header: RegExp): string[][] {
  const i = lines.findIndex(l => header.test(l));
  if (i < 0) return [];
  const rows: string[][] = [];
  for (const line of lines.slice(i + 2)) {
    if (!line.trim().startsWith('|')) break;
    rows.push(cells(line));
  }
  return rows;
}

const gravidades: Qualificador[] = tableAt(/^\|\s*Grau\s*\|\s*Soma/)
  .map(([c, soma, leitura]) => {
    const [nome, ...resto] = plain(leitura).split(':');
    return {
      codigo: plain(c), nome: nome.trim(), descricao: resto.join(':').trim(), grupo: 'gravidade' as const,
      extra: soma === '—' ? '' : soma,
    };
  })
  // G1 (most severe) first, G0 (nothing to grade) last
  .sort((a, b) => (a.codigo === 'G0' ? 1 : b.codigo === 'G0' ? -1 : a.codigo.localeCompare(b.codigo)));

export const criteriosGravidade: CriterioGravidade[] = tableAt(/^\|\s*Critério\s*\|/)
  .map(([c, n0, n1, n2]) => ({ criterio: plain(c), notas: [n0, n1, n2] }));

const evidencias: Qualificador[] = bulletsAfter(/^\*\*Definição A/).map(([c, d]) => ({
  codigo: c, nome: c.replace(/^ev-/, ''), descricao: d, grupo: 'evidencia',
}));

const NOMES_EV: Record<string, string> = {
  'ev-confirmed': 'Confirmado',
  'ev-contested': 'Contestado',
  'ev-alleged': 'Alegado',
  'ev-inference': 'Inferência',
};
for (const e of evidencias) e.nome = NOMES_EV[e.codigo] ?? e.nome;

const semPadrao: Qualificador = {
  codigo: 'sem-padrao',
  nome: 'Classificada, sem padrão',
  descricao:
    'A ficha foi examinada e não repete nenhum dos padrões P01–P14. Não quer dizer que o fato seja menos grave: ' +
    'a gravidade e a dimensão da ficha dizem isso. Serve para separar "classificada sem padrão" de "ainda não classificada".',
  grupo: 'classificacao',
};

export const metodologiaVersao = (methodology.match(/\*\*Versão:\*\*\s*([\d.]+)/) || [])[1] ?? '';
export const metodologiaData = (methodology.match(/\*\*Última atualização:\*\*\s*([\d-]+)/) || [])[1] ?? '';
export const evidenciaPendente = /TODO: definição do mantenedor/.test(methodology);

export const grupos = { padroes, candidatos, dimensoes, gravidades, evidencias, semPadrao };

const todos = [...padroes, ...candidatos, ...dimensoes, ...gravidades, ...evidencias, semPadrao];
const porCodigo = new Map(todos.map(q => [q.codigo.toLowerCase(), q]));

/** Tag that follows the qualifier syntax (P.., D.., G.., ev-..), defined or not. */
export function pareceQualificador(tag: string): boolean {
  return /^(P\d{2}[\w-]*|D\d{2}|G[0-4]|ev-[a-z]+|sem-padrao)$/i.test(tag);
}

export function qualificador(tag: string): Qualificador | undefined {
  return porCodigo.get(tag.toLowerCase());
}

/** Anchor id on /qualificadores for a tag. */
export const ancora = (tag: string) => `q-${tag.toLowerCase()}`;

/** Short label for tooltips: "G2 · Grave", "D05 · Desvio e corrupção". */
export function rotulo(tag: string): string | undefined {
  const q = qualificador(tag);
  if (!q) return pareceQualificador(tag) ? `${tag} · código em revisão na metodologia` : undefined;
  return q.grupo === 'candidato' ? `${q.codigo} · candidato a subpadrão` : `${q.codigo} · ${q.nome}`;
}
