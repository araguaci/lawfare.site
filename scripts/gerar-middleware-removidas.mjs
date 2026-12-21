#!/usr/bin/env node
// Writes middleware.js (Vercel Routing Middleware) so that /evento/{id} of a
// ficha removed from the corpus answers 410 Gone instead of 404.
//
// Vercel needs the matcher as a literal in the file, so the file is generated
// from src/data/removidas.json: the middleware runs only on those paths and
// never on the rest of the site. Run by `pnpm build`; commit the result.

import { readFileSync, writeFileSync } from 'node:fs';

const raiz = new URL('../', import.meta.url);
const removidas = JSON.parse(readFileSync(new URL('src/data/removidas.json', raiz), 'utf8'));

const fichas = Object.fromEntries(
  Object.entries(removidas)
    .sort(([a], [b]) => Number(a) - Number(b))
    .map(([id, r]) => {
      // A duplicate points to the ficha that stayed: "Duplicata com data errada da id 662."
      const canonica = /duplicata[^.]*\bid (\d+)/i.exec(r.motivo ?? '')?.[1];
      return [id, { titulo: r.titulo, data: r.data_evento, retirada: r.retirada_em, motivo: r.motivo, canonica }];
    }),
);
const matcher = Object.keys(fichas).flatMap((id) => [`/evento/${id}`, `/evento/${id}/`]);

const codigo = `// Gerado por scripts/gerar-middleware-removidas.mjs a partir de
// src/data/removidas.json. Não edite à mão: rode \`pnpm build\`.
//
// Fichas retiradas do acervo respondem 410 Gone em /evento/{id}.

export const config = {
  matcher: ${JSON.stringify(matcher, null, 2).replace(/\n/g, '\n  ')},
};

const FICHAS = ${JSON.stringify(fichas, null, 2)};

const escapar = (texto) =>
  String(texto ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

const dataBr = (iso) => (iso ? String(iso).slice(0, 10).split('-').reverse().join('/') : '');

export default function middleware(request) {
  const id = new URL(request.url).pathname.split('/')[2];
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
\${ficha.canonica ? \`<p>O fato está na <a href="/evento/\${ficha.canonica}">ficha #\${ficha.canonica}</a>.</p>\` : ''}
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
console.log(`middleware.js: ${Object.keys(fichas).length} fichas removidas respondem 410`);
