import { readFile } from 'node:fs/promises';
import path from 'node:path';
import matter from 'gray-matter';
import { marked } from 'marked';
import { reescreverEnderecos } from './linksPosts';

marked.use({ gfm: true, breaks: true });

/** Remove linhas de atributos estilo Kramdown, ex.: `{: .prompt-danger }` */
function stripKramdownIAL(body: string): string {
  return body.replace(/^\{:[^\n]*\}\s*$/gm, '');
}

/** Separa notas coladas (`[^8][^11]`), que o marked leria como um só link: texto ^8, destino ^11. */
function separarNotas(body: string): string {
  return body.replace(/(\[\^[^\]\s]+\])(?=\[\^)/g, '$1 ');
}

/** Caminho público para o arquivo em `public/` (ex.: `/_posts/indecoro/foo.md`). */
export function fontePathToPublicUrl(fonte: string | undefined): string | null {
  if (!fonte || fonte === 'N/A') return null;
  const normalized = fonte.replace(/\\/g, '/').trim();
  if (!normalized.startsWith('_posts/')) return null;
  return `/${normalized}`;
}

export function resolveFonteFilePath(fonte: string | undefined): string | null {
  if (!fonte || fonte === 'N/A') return null;
  const normalized = fonte.replace(/\\/g, '/').trim();
  if (!normalized.startsWith('_posts/')) return null;
  return path.join(process.cwd(), 'public', normalized);
}

/** Markdown from the timeline (front matter allowed) to HTML with this site's addresses. */
export async function renderMarkdown(raw: string): Promise<string> {
  const { content } = matter(raw);
  const cleaned = separarNotas(stripKramdownIAL(content));
  return reescreverEnderecos(await marked.parse(cleaned));
}

export type FonteMarkdownResult = {
  html: string;
  publicUrl: string;
};

export async function loadFonteMarkdown(
  fonte: string | undefined
): Promise<FonteMarkdownResult | null> {
  const filePath = resolveFonteFilePath(fonte);
  const publicUrl = fontePathToPublicUrl(fonte);
  if (!filePath || !publicUrl) return null;

  try {
    const raw = await readFile(filePath, 'utf-8');
    return { html: await renderMarkdown(raw), publicUrl };
  } catch {
    return null;
  }
}
