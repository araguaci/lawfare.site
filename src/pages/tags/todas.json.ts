import type { APIRoute } from 'astro';
import { tagRegistry } from '../../data/tagRegistry';
import { isCodigoTag, ordenarTags } from '../../lib/tagCatalogo';

// Full theme-tag list for the /tags filter, loaded on demand so the page HTML
// only carries tags used by two or more events. Rows: [tag, slug, count].
export const GET: APIRoute = () => {
  const { tagCounts, tagToSlug } = tagRegistry;
  const rows = ordenarTags([...tagCounts.entries()].filter(([tag]) => !isCodigoTag(tag)))
    .map(([tag, count]) => [tag, tagToSlug.get(tag), count]);
  return new Response(JSON.stringify(rows), {
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
};
