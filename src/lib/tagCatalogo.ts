// Classification codes (gravity G, dimension D, pattern P) and `sem-padrao`
// are shown apart from theme tags on /tags.
const CODIGO = /^(G\d|D\d\d|P\d\d(?:[a-z]|-[A-Z])?|sem-padrao)$/;

export function isCodigoTag(tag: string): boolean {
  return CODIGO.test(tag);
}

export type GrupoCodigo = { titulo: string; prefixo: string };

export const GRUPOS_CODIGO: GrupoCodigo[] = [
  { titulo: 'Gravidade', prefixo: 'G' },
  { titulo: 'Dimensões', prefixo: 'D' },
  { titulo: 'Padrões sistêmicos', prefixo: 'P' },
];

/** Most used first, then alphabetical. */
export function ordenarTags(rows: [string, number][]): [string, number][] {
  return rows.sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'pt-BR'));
}

/** Natural code order: G0…G4, D00…D12, P01, P01-B, P03-A, P04b… */
export function ordenarCodigos(rows: [string, number][]): [string, number][] {
  return rows.sort((a, b) => a[0].localeCompare(b[0], 'en', { numeric: true }));
}
