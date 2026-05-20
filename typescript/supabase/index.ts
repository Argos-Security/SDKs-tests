// supabase/functions/hello/index.ts
//
// Drop this file into a Supabase Edge Function and run:
//   supabase functions serve hello --env-file ./.env.local
//
// Then test:
//   curl http://localhost:54321/functions/v1/hello
//
// Supabase Edge Functions run on Deno; this file is NOT TypeScript-compiled
// here because the dev container does not have Deno installed. The wiring
// below is the canonical pattern documented in the SDK's README.

import { ArgosClient } from 'argos-sdk/client';
import { createSupabaseMiddleware } from 'argos-sdk/middleware/supabase';

declare const Deno: { env: { get(k: string): string | undefined }; serve(handler: (req: Request) => Promise<Response>): void };

const argos = new ArgosClient({
  apiKey: Deno.env.get('ARGOS_API_KEY') ?? 'argus_env_f52569707c0778c53a85203022e59a95',
});

const todos = [
  { id: 1, text: 'Learn Deno', completed: false },
  { id: 2, text: 'Integrate Argos', completed: true },
];

Deno.serve(createSupabaseMiddleware(argos, { mode: 'sync' })(async (req) => {
  const url = new URL(req.url);

  if (req.method === 'GET' && url.pathname === '/') {
    return new Response(JSON.stringify({ ok: true, framework: 'supabase-edge' }), {
      headers: { 'content-type': 'application/json' },
    });
  }
  if (req.method === 'GET' && url.pathname.endsWith('/api/todos')) {
    return new Response(JSON.stringify(todos), {
      headers: { 'content-type': 'application/json' },
    });
  }
  if (req.method === 'POST' && url.pathname.endsWith('/api/todos')) {
    const body = await req.json().catch(() => ({}));
    const todo = { id: todos.length + 1, text: body.text ?? '', completed: false };
    todos.push(todo);
    return new Response(JSON.stringify(todo), {
      headers: { 'content-type': 'application/json' },
    });
  }
  return new Response('Not Found', { status: 404 });
}));
