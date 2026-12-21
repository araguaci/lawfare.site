#!/usr/bin/env node
// Writes middleware.js (Vercel Routing Middleware) for the ids that left the
// corpus, so /evento/{id} answers with a real status code:
//   - 301 to the ficha that stayed (src/data/redirects.json: duplicate,
//     merge or id change). Astro's own redirects are meta-refresh pages
//     served with 200; they stay as a fallback.
//   - 410 Gone for a ficha removed for good (src/data/removidas.json).
//
// Vercel needs the matcher as a literal in the file, so the file is generated:
// the middleware runs only on those paths and never on the rest of the site.
// Run by `pnpm build`; commit the result.

import { readFileSync, writeFileSync } from 'node:fs';

const raiz = new URL('../', import.meta.url);
const removidas = JSON.parse(readFileSync(new URL('src/data/removidas.json', raiz), 'utf8'));

const redirects = JSON.parse(readFileSync(new URL('src/data/redirects.json', raiz), 'utf8'));
const porNumero = ([a], [b]) => Number(a) - Number(b);

// Follow chains (a -> b -> c) so every old id lands on a live ficha in one hop
const destino = (id, vistos = new Set()) => {
  const proximo = redirects[id]?.novo_id;
  if (proximo === undefined || vistos.has(id)) return Number(id);
  vistos.add(id);
  return destino(String(proximo), vistos);
};
const destinos = Object.fromEntries(Object.keys(redirects).sort((a, b) => Number(a) - Number(b)).map((id) => [id, destino(id)]));

const fichas = Object.fromEntries(
  Object.entries(removidas)
    .filter(([id]) => !(id in destinos))
    .sort(porNumero)
    .map(([id, r]) => [id, { titulo: r.titulo, data: r.data_evento, retirada: r.retirada_em, motivo: r.motivo }]),
);
const matcher = [...Object.keys(destinos), ...Object.keys(fichas)]
  .sort((a, b) => Number(a) - Number(b))
  .flatMap((id) => [`/evento/${id}`, `/evento/${id}/`]);

const codigo = `// Gerado por scripts/gerar-middleware-removidas.mjs a partir de
// src/data/removidas.json. Não edite à mão: rode \`pnpm build\`.
//
// Ids que saíram do acervo: 301 para a ficha que ficou (redirects.json)
// ou 410 Gone para a ficha retirada (removidas.json).

export const config = {
  matcher: ${JSON.stringify(matcher, null, 2).replace(/\n/g, '\n  ')},
};

const DESTINOS = ${JSON.stringify(destinos)};

const FICHAS = ${JSON.stringify(fichas, null, 2)};

const escapar = (texto) =>
  String(texto ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

const dataBr = (iso) => (iso ? String(iso).slice(0, 10).split('-').reverse().join('/') : '');

export default function middleware(request) {
  const url = new URL(request.url);
  const id = url.pathname.split('/')[2];
  if (DESTINOS[id] !== undefined) {
    return new Response(null, {
      status: 301,
      headers: { Location: \`/evento/\${DESTINOS[id]}\`, 'Cache-Control': 'public, max-age=86400' },
    });
  }
  const ficha = FICHAS[id];
  if (!ficha) return;

  const html = \`<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<meta name="robots" content="noindex" />
<title>Ficha #\${id} retirada · LAWFARE</title>
<link rel="stylesheet" href="/styles/global.css" />
</head>
<body>
<main class="container" style="max-width:42rem;margin:4rem auto;padding:0 1rem">
<p><a href="/">LAWFARE</a></p>
<h1>Ficha #\${id} retirada do acervo</h1>
<p><strong>\${escapar(ficha.titulo)}</strong>\${ficha.data ? \` (\${dataBr(ficha.data)})\` : ''}</p>
<p>Retirada em \${dataBr(ficha.retirada)}.\${ficha.motivo ? \` Motivo: \${escapar(ficha.motivo)}\` : ''}</p>
<p>O número não volta a ser usado.</p>
<p><a href="/">Voltar à linha do tempo</a> · <a href="/qualificadores">Metodologia</a></p>
</main>
</body>
</html>\`;

  return new Response(html, {
    status: 410,
    headers: {
      'Content-Type': 'text/html; charset=utf-8',
      'Cache-Control': 'public, max-age=3600',
    },
  });
}
`;

writeFileSync(new URL('middleware.js', raiz), codigo);
console.log(
  `middleware.js: ${Object.keys(destinos).length} ids com 301, ${Object.keys(fichas).length} fichas removidas com 410`,
);
