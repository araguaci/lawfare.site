import { spawn } from 'node:child_process';
import { defineConfig } from 'astro/config';
import { fileURLToPath } from 'node:url';
import { readFileSync } from 'node:fs';
import sitemap from '@astrojs/sitemap';

// Ids que saíram do acervo por duplicata, fusão ou troca de id no timeline
// apontam para a ficha que ficou (gerado por scripts/sync-from-timeline.py).
const idRedirects = JSON.parse(
  readFileSync(new URL('./src/data/redirects.json', import.meta.url), 'utf8'),
);
// Legacy standalone pages copied to public/ by scripts/importar-secoes.py:
// Astro does not see them, so they go into the sitemap by hand.
const paginasCopiadas = JSON.parse(
  readFileSync(new URL('./src/data/secoes.json', import.meta.url), 'utf8'),
)
  .filter((p) => p.tipo === 'pagina' && p.slug !== 'viewer')
  .map((p) => `https://www.lawfare.site${p.url}`);

const redirects = Object.fromEntries(
  Object.entries(idRedirects).map(([oldId, info]) => [`/evento/${oldId}`, `/evento/${info.novo_id}`]),
);

function lawfareOg() {
  return {
    name: 'lawfare-og',
    hooks: {
      'astro:build:done': async ({ dir }) => {
        if (process.env.LAWFARE_SKIP_OG === '1') {
          console.log('[og] geração ignorada (LAWFARE_SKIP_OG=1)');
          return;
        }
        const outDir = fileURLToPath(dir);
        const cwd = fileURLToPath(new URL('.', import.meta.url));
        await new Promise((resolve, reject) => {
          const child = spawn(process.execPath, ['scripts/generate-og.mjs', outDir], {
            cwd,
            stdio: 'inherit',
          });
          child.on('error', reject);
          child.on('exit', (code) => {
            if (code === 0) resolve();
            else reject(new Error(`[og] saiu com código ${code}`));
          });
        });
      },
    },
  };
}

export default defineConfig({
  site: 'https://www.lawfare.site',
  output: 'static',
  redirects,
  integrations: [
    // Gera /sitemap-index.xml, já anunciado no robots.txt. Fora: dados
    // brutos, RSS e a página offline do service worker.
    sitemap({
      customPages: paginasCopiadas,
      filter: (page) => !/^\/(dados|offline)(\/|$)|\.(json|xml)$/.test(new URL(page).pathname),
      // Fichas são linkadas e declaram canonical sem barra final.
      serialize: (item) => ({ ...item, url: item.url.replace(/(\/evento\/[^/]+)\/$/, '$1') }),
    }),
    lawfareOg(),
  ],
  build: {
    assets: '_assets',
  },
  vite: {
    build: {
      chunkSizeWarningLimit: 1000,
      // Scripts above 1 KB (theme switcher, /tags filter) go to a hashed file
      // cached for a year instead of being repeated in every page's HTML.
      assetsInlineLimit: 1024,
    },
  },
});
