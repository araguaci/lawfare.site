import type { APIRoute } from 'astro';
import { categoriaCss } from '../../types/evento';

export const GET: APIRoute = () =>
  new Response(categoriaCss(), {
    headers: { 'Content-Type': 'text/css; charset=utf-8' },
  });
