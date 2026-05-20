# Supabase Edge Functions — Deno runtime

Supabase Edge Functions run on **Deno**, not Node. They cannot be smoke-tested
in this dev container (Deno isn't installed). To verify the SDK middleware
works end-to-end:

1. Install Supabase CLI: <https://supabase.com/docs/guides/cli>
2. Copy `index.ts` to `supabase/functions/hello/index.ts` in a real project
3. Run `supabase functions serve hello`
4. `curl http://localhost:54321/functions/v1/hello`

The wiring here is the canonical pattern from
[`sdk/argus-ts/src/argos/middleware/supabase.ts`](../../../argus-ts/src/argos/middleware/supabase.ts).
