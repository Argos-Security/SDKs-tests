# Argos SDK Integration Test Suite

> **One runnable demo per (language × framework) combination that an Argos SDK
> claims to support.** Every runnable demo exposes the same three routes
> through that SDK's middleware:
>
> * `GET /` → `{"ok":true,"framework":"<name>"}`
> * `GET /api/todos` → a JSON list
> * `POST /api/todos` → accepts `{"text":"..."}` and returns the created todo
>
> The same `POST` is also used to prove the SDK blocks an XSS payload.

This repository is the proof that the framework integrations in the SDK
READMEs actually work. Its rule is simple: **no row may claim more than CI
executes.** The matrix below is generated from `_harness/matrix.json`, and a CI
summary job fails if any listed row did not execute and pass. Do not edit the
table by hand.

---

## How the proof works

1. **A hermetic mock backend.** [`_harness/mock_argos.py`](_harness/mock_argos.py)
   implements the small wire contract the SDKs use (`/api/v1/me`,
   `/api/v1/spec`, blocklist checks, `/api/v1/ingest`). It returns `BLOCK` only
   when the request body contains a known attack marker. No network, API key,
   or production ML verdict is involved.
2. **One runner.** [`_harness/runner.py`](_harness/runner.py) starts each demo
   with `ARGOS_BASE_URL=http://127.0.0.1:19700`, asserts the three routes, then
   sends `POST /api/todos` with `<script>alert('argos-xss')</script>` and
   requires a 403 + `X-Argos-Verdict: BLOCK` (or an explicit challenge).
3. **It proves the middleware ran.** After the requests, the runner asks the
   mock how many ingest calls it saw. A demo that answers correctly while
   bypassing the SDK fails the run.
4. **The matrix is checked.** [`_harness/check_matrix.py`](_harness/check_matrix.py)
   renders this table and fails if it drifts. [`_harness/check_ci.py`](_harness/check_ci.py)
   fails if any CI row is missing, skipped, or failed.

---

## Coverage matrix

<!-- BEGIN GENERATED COVERAGE MATRIX -->
| Language | Framework | Status | What CI executes | Demo | Notes |
|---|---|---|---|---|---|
| Go | Gin | ✅ verified | smoke + BLOCK | `go/gin` | SDK middleware: middleware.Gin |
| Go | Echo | ✅ verified | smoke + BLOCK | `go/echo` | SDK middleware: middleware.Echo |
| Go | Fiber | ✅ verified | smoke + BLOCK | `go/fiber` | SDK middleware: middleware.Fiber |
| Go | Chi | ✅ verified | smoke + BLOCK | `go/chi` | SDK middleware: middleware.Chi |
| Go | net/http | ✅ verified | smoke + BLOCK | `go/nethttp` | SDK middleware: middleware.HTTP |
| TypeScript | Express | ✅ verified | smoke + BLOCK | `typescript/express` | SDK middleware: createExpressMiddleware |
| TypeScript | Fastify | ✅ verified | smoke + BLOCK | `typescript/fastify` | SDK middleware: argusFastify plugin |
| TypeScript | Koa | ✅ verified | smoke + BLOCK | `typescript/koa` | SDK middleware: createKoaMiddleware |
| TypeScript | Next.js | ⚙️ build-only | build only | `typescript/nextjs` | Next.js edge middleware cannot read the request body (the SDK intentionally sends body:''); CI proves the App Router project builds, not request-level body blocking. |
| TypeScript | Supabase Edge Functions | 📄 reference-only | not executed | `typescript/supabase` | Requires the Supabase CLI + Deno runtime. The wiring file is present but is not executed by CI. |
| JavaScript | Express | ✅ verified | smoke + BLOCK | `javascript/express` | JavaScript consumer of the TypeScript SDK |
| JavaScript | Fastify | ✅ verified | smoke + BLOCK | `javascript/fastify` | JavaScript consumer of the TypeScript SDK |
| Python | FastAPI | ✅ verified | smoke + BLOCK | `python/fastapi` | SDK middleware: FastAPIMiddleware |
| Python | Flask | ✅ verified | smoke + BLOCK | `python/flask` | SDK middleware: FlaskMiddleware (sync mode) |
| Python | Django | ✅ verified | smoke + BLOCK | `python/django` | SDK middleware: argos.middleware.django.DjangoMiddleware |
| Python | Starlette | ✅ verified | smoke + BLOCK | `python/starlette` | SDK middleware: StarletteMiddleware |
| PHP | Plain PHP | ✅ verified | smoke + BLOCK | `php/plain` | SDK middleware: PlainPHP\ArgosMiddleware |
| PHP | Laravel | ✅ verified | smoke + BLOCK | `php/laravel` | SDK middleware: Laravel\ArgosMiddleware via ArgosServiceProvider |
| PHP | Symfony | ✅ verified | smoke + BLOCK | `php/symfony` | The PHP SDK has no native Symfony subscriber; this demo uses a thin kernel.request adapter around the SDK client. |
| PHP | WordPress | 📄 reference-only | not executed | `php/wordpress` | Requires a WordPress install (PHP + MySQL) and the WP drop-in. No WordPress runtime is provisioned for CI. |
| Ruby | Sinatra | ✅ verified | smoke + BLOCK | `ruby/sinatra` | SDK middleware: Argos::Middleware (Rack) |
| Ruby | Roda | ✅ verified | smoke + BLOCK | `ruby/roda` | SDK middleware: Argos::Middleware (Rack) |
| Ruby | Rails | ✅ verified | smoke + BLOCK | `ruby/rails` | SDK Railtie auto-injects Argos::Middleware |
| Ruby | Hanami | 📄 reference-only | not executed | `ruby/hanami` | Requires a full `hanami new` application and the Hanami CLI. The wiring snippet is present; CI does not provision Hanami. |
| Rust | Actix-web | ✅ verified | smoke + BLOCK | `rust/actix-web` | SDK middleware: ArgosMiddlewareFactory |
| Rust | Axum | ✅ verified | smoke + BLOCK | `rust/axum` | SDK middleware: ArgosLayer |
| Rust | Rocket | ✅ verified | smoke + BLOCK | `rust/rocket` | SDK middleware: ArgosFairing |
| Rust | Warp | ✅ verified | smoke + BLOCK | `rust/warp` | SDK middleware: argos_filter_with_body |
| Rust | Tide | ✅ verified | smoke + BLOCK | `rust/tide` | SDK middleware: ArgosMiddleware (dedicated Tokio bridge) |
| Rust | Poem | ✅ verified | smoke + BLOCK | `rust/poem` | SDK middleware: ArgosMiddlewarePo |
| Rust | Salvo | ✅ verified | smoke + BLOCK | `rust/salvo` | SDK middleware: ArgosHandler |
| Rust | Loco | ≈️ approximation | smoke + BLOCK | `rust/loco` | Not a real Loco app: exercises the SDK's loco feature, which re-exports the Axum layer. Kept as an approximation, not a Loco framework proof. |
| C# | ASP.NET Core | ✅ verified | smoke + BLOCK | `csharp/aspnetcore` | SDK middleware: UseArgos. Builds against the sibling argos-CSharp projects via ProjectReference (no DLL snapshot). |
| C# | ASP.NET Web API (legacy) | 📄 reference-only | not executed | `csharp/aspnet` | Targets .NET Framework / System.Web and IIS; cannot build or run on Linux. Wiring docs only. |
| C# | Azure Functions | 📄 reference-only | not executed | `csharp/azurefunctions` | Requires Azure Functions Core Tools (`func`) and a Functions host. Wiring docs only. |
| Dart | Shelf | ✅ verified | smoke + BLOCK | `dart/shelf` | SDK middleware: createShelfMiddleware |
| Dart | Alfred | ✅ verified | smoke + BLOCK | `dart/alfred` | SDK middleware: createAlfredMiddleware |
| Dart | Dart Frog | 📄 reference-only | not executed | `dart/dart-frog` | Requires the `dart_frog` CLI to scaffold the surrounding project. Middleware snippet only. |
| Dart | Conduit | 📄 reference-only | not executed | `dart/conduit` | Requires the `conduit` CLI and an ORM-scaffolded project. Middleware snippet only. |
| Dart | Serverpod | 📄 reference-only | not executed | `dart/serverpod` | Requires the Serverpod CLI and its RPC runtime. Helper snippet only. |
| Dart | Appwrite Functions | 📄 reference-only | not executed | `dart/appwrite` | Requires the Appwrite Dart runtime and a deployed function. Handler snippet only. |
| Dart | Firebase Functions | 📄 reference-only | not executed | `dart/firebase` | Requires the Firebase CLI, emulator suite, and the experimental Dart Functions plugin. Handler snippet only. |
| Java | Spring WebMVC | ✅ verified | smoke + BLOCK | `java/spring` | SDK middleware: ArgosSpringInterceptor + ArgosServletFilter on embedded Tomcat. |
<!-- END GENERATED COVERAGE MATRIX -->

### Status legend

| Status | Meaning |
|---|---|
| **✅ verified** | CI builds the demo, boots it against the mock, asserts the three routes, asserts the XSS `POST` is blocked (403 + SDK verdict), and confirms the SDK actually called ingest. |
| **⚙️ build-only** | CI compiles the demo only. It is a real project, but the integration cannot be asserted at request level for the reason in the Notes column. |
| **≈️ approximation** | CI runs the demo, but it exercises an SDK feature alias/layer rather than the named framework itself. The Notes column says exactly what is missing. |
| **📄 reference-only** | No CI execution. The folder is wiring documentation for a runtime that is not provisioned here. The Notes column says what would be required. |

A row is never allowed to be `verified` unless it is in the CI matrix. The
checker enforces that invariant.

---

## Run a demo by hand

The demos are normal framework projects. Start the mock backend in one shell:

```bash
python3 _harness/mock_argos.py --port 19700
```

Then, in another shell, pick a demo and run it with the SDK pointed at the mock:

```bash
cd go/gin
PORT=18101 \
ARGOS_API_KEY=argos_test_key_local \
ARGOS_BASE_URL=http://127.0.0.1:19700 \
go run .
```

Every demo honours `PORT`, `ARGOS_API_KEY`, and `ARGOS_BASE_URL`. Without
`ARGOS_BASE_URL` it falls back to the production URL, which is useful for a
manual demo but not deterministic enough for CI.

```bash
# Healthy
curl -i http://127.0.0.1:18101/api/todos

# Must be blocked
curl -i -X POST http://127.0.0.1:18101/api/todos \
  -H 'content-type: application/json' \
  -d '{"text":"<script>alert(1)</script>"}'
# → HTTP/1.1 403 ... X-Argos-Verdict: BLOCK
```

### Run the whole suite

```bash
# Starts the mock automatically if it is not already running.
python3 _harness/runner.py

# One row, with build skipped (useful after a first run):
python3 _harness/runner.py --only go-gin --skip-build

# Machine-readable output for CI:
python3 _harness/runner.py --json results.json --results-dir results
```

The runner refuses to start a demo on a port that is already occupied, kills
the whole process group afterwards, and waits for the port to be released.
That keeps runs deterministic and stops a stale server from producing a false
pass.

### CI prerequisites

The demos link to the sibling SDK repositories by relative path. Every row in
`_harness/matrix.json` therefore declares `sdk_repo` (the private repository)
and `sdk_path` (the directory it must occupy next to `SDKs-tests/`); the
workflow clones exactly that one repository per job, ahead of the toolchain
setup, and asserts the checkout exists. Adding a row without those fields
fails `_harness/check_matrix.py`.

Because the SDK repositories are private, the `SDK_READ_TOKEN` Actions secret
must be a **read-only** token that can clone them. If the secret is missing,
the workflow fails with an explicit error rather than falling back to a
compiled snapshot.

A row is also responsible for the SDK build prerequisites:

* **Node (TypeScript/JavaScript):** `npm install` links `file:../../../argus-ts`
  as a symlink, and npm does not install dependencies for a linked package.
  The runner runs `npm ci --omit=dev` in the SDK checkout first, because
  `dist/` imports `ajv` and `fastify-plugin`. This is the same step the SDK's
  own CI uses and matches what a published consumer receives.
* **C#:** the ASP.NET demo uses `ProjectReference` entries into
  `argos-CSharp`, so `dotnet build` compiles the SDK sources as part of the
  demo build.
* **Python/PHP/Ruby/Rust/Dart/Java:** the demo's own install command resolves
  the SDK from the sibling checkout (editable install, Composer path
  repository, Bundler path gem, Cargo path dependency, pub path dependency,
  and Gradle included build respectively).

No production API key is needed: CI always uses the local mock.

---

## Audit: gaps found and fixed

Initial audit of the previous matrix against the demos and the SDK READMEs:

* **Rows claimed "verified" that had no source at all:** Dart Shelf and Dart
  Alfred only had a `pubspec.yaml`; Python Django only had a README; Ruby Rails
  and PHP Laravel only had wiring notes; Java had no demo anywhere. All of
  these now have real projects or are honestly marked reference-only.
* **Missing claimed combinations:** Python Django, TypeScript Next.js, PHP
  Laravel, PHP Symfony, Java Spring, Ruby Rails, Dart Shelf, Dart Alfred,
  Rust actix/axum (plus the existing Rust extras) — all added.
* **Broken demos:** Go demos referenced the old `gitlab.com` module path; the
  C# demo referenced the wrong SDK path and is now a `ProjectReference` to
  `argos-CSharp`; Laravel had no storage directories and no CSRF-exempt API
  routes; Next had an export/path error; Dart had no server entry points; Java
  had no application at all.
* **Rows that claimed more than CI ran:** the old README marked hand-verified
  rows without a reproducible runner. They are now driven by the same runner
  and CI matrix as everything else, or downgraded to build-only/reference-only.
* **A stale production-backend dependency:** all demos now point at the local
  mock during tests. The old "BLOCK can fluctuate because the gateway is
  flapping" caveat no longer applies to this suite.

---

## What is not covered (honest list)

These are the rows that are **not** fully request-level verified, and why:

| Row | Status | Why it is not a full proof |
|---|---|---|
| TypeScript / Next.js | build-only | Next.js middleware runs on the Edge runtime. The SDK's Next adapter intentionally sends `body: ''` (Edge cannot reliably read a body), so an XSS body cannot reach the verdict engine. CI proves the full App Router project builds; it does not claim request-level body blocking. |
| Rust / Loco | approximation | There is no Loco CLI scaffold here. The SDK's `loco` feature is a re-export of the Axum layer, so this demo proves that layer, not Loco's own request pipeline. |
| PHP / Symfony | verified (adapter) | The PHP SDK ships native Laravel/WordPress/PlainPHP middleware but **no Symfony subscriber**. This demo contains the thin `kernel.request` adapter (`php/symfony/src/ArgosSubscriber.php`) that a Symfony app needs. It is not native SDK middleware. |
| PHP / WordPress | reference-only | Requires a WordPress install (PHP + MySQL) and the WP drop-in. Not provisioned. |
| Ruby / Hanami | reference-only | Requires a full `hanami new` application and the Hanami CLI. Wiring snippet only. |
| Dart / Dart Frog | reference-only | Requires the `dart_frog` CLI and a scaffolded project. The Shelf middleware it re-exports is verified separately. |
| Dart / Conduit | reference-only | Requires the `conduit` CLI, routing, and ORM scaffold. |
| Dart / Serverpod | reference-only | RPC runtime, generated protocol, and Serverpod CLI are required. |
| Dart / Appwrite Functions | reference-only | Requires the Appwrite Dart runtime and a deployed function. |
| Dart / Firebase Functions | reference-only | Requires Firebase CLI, emulator suite, and the experimental Dart Functions plugin. |
| C# / ASP.NET Web API (legacy) | reference-only | Targets .NET Framework / `System.Web` and IIS; cannot build or run on Linux. |
| C# / Azure Functions | reference-only | Requires Azure Functions Core Tools (`func`) and a Functions host. |
| TypeScript / Supabase Edge | reference-only | Requires the Supabase CLI and the Deno runtime. The wiring file is present but not executed. |

Also note: the demos exercise **synchronous** middleware modes. Async/queued
mode is supported by the SDKs but is harder to assert deterministically and is
not part of this suite.

---

## Repository layout

```
SDKs-tests/
├── _harness/
│   ├── matrix.json        # single source of truth for rows and CI commands
│   ├── mock_argos.py      # hermetic Argos API stand-in
│   ├── runner.py          # build/start/assert every runnable demo
│   ├── check_matrix.py    # render/verify README + emit Actions matrix
│   └── check_ci.py        # fail unless every CI row executed and passed
├── go/{gin,echo,fiber,chi,nethttp}/
├── typescript/{express,fastify,koa,nextjs,supabase}/
├── javascript/{express,fastify}/
├── python/{fastapi,flask,django,starlette}/
├── php/{plain,laravel,symfony,wordpress}/
├── ruby/{sinatra,roda,rails,hanami}/
├── rust/{actix-web,axum,rocket,warp,tide,poem,salvo,loco}/
├── csharp/{aspnetcore,aspnet,azurefunctions}/
├── java/spring/
└── dart/{shelf,alfred,dart-frog,conduit,serverpod,appwrite,firebase}/
```

Each leaf directory is a self-contained project: source, build config
(`go.mod` / `package.json` / `requirements.txt` / `composer.json` / `Gemfile` /
`Cargo.toml` / `.csproj` / `build.gradle.kts` / `pubspec.yaml`), and the exact
commands CI uses are in `_harness/matrix.json`.

---

## Historical verification log

[`VERIFICATION.md`](VERIFICATION.md) is the previous session's manual log. It is
kept for history only; its numbers were produced against the live production
gateway and are **not** the current contract. The current contract is the
generated matrix above plus the CI summary check.

## License

MIT. See [LICENSE](LICENSE). Copyright (C) 2026 Argos-Security <contact@argossecops.com>.
