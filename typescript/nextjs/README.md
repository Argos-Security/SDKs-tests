# Next.js — build-only proof

This is a complete Next.js App Router project (not just a middleware snippet).
CI runs `next build`; it does **not** start the server or assert request
blocking.

Why not full verification: Next.js middleware runs on the Edge runtime. The
SDK's Next adapter intentionally sends an empty body (`body: ''`) because Edge
middleware cannot reliably read a request body. An XSS payload delivered in a
`POST /api/todos` body therefore cannot reach the verdict engine through this
middleware. The route handlers still work, and the middleware wiring compiles,
but claiming "verified BLOCK" here would be false advertising.

To run by hand:

```bash
npm install
npm run build
npm run start -- -p 18114
```
