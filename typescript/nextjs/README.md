# Next.js — build-only test

Next.js requires a full project scaffold (`pages/` or `app/`, `next.config.js`,
`package.json` with `next` script) to actually boot. We've already verified
the SDK's Next.js middleware **compiles** in the parent SDK's own test suite.

The file `middleware.ts` shows the **exact wiring** you'd put in your own
Next.js project at the project root. Copy it into your app, add
`argos-sdk` as a dependency, and Next.js will pick it up automatically.

To verify the import surface compiles:

```bash
cd <your-next-project>
npm install argos-sdk
cp middleware.ts ./middleware.ts
npx tsc --noEmit middleware.ts
```
