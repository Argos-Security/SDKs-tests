# Argos SDK Integration Test Suite

> **One minimal demo app per (language × framework) combination** that the
> Argos SDKs claim to support. Each app wires up the SDK's middleware and
> exposes the same three routes: `GET /`, `GET /api/todos`, `POST /api/todos`.

Use this folder to:

- **Smoke-test every framework integration** before a release.
- **Demo each SDK to a developer in their language of choice.**
- **Catch breaking changes in the SDK middleware contracts.**

---

## Coverage matrix

| Language    | Framework            | Status      | How to run                                        |
|-------------|----------------------|-------------|---------------------------------------------------|
| **Go**      | Gin                  | ✅ verified | `cd go/gin && go run .`                           |
| Go          | Echo                 | ✅ verified | `cd go/echo && go run .`                          |
| Go          | Fiber                | ✅ verified | `cd go/fiber && go run .`                         |
| Go          | Chi                  | ✅ verified | `cd go/chi && go run .`                           |
| Go          | net/http             | ✅ verified | `cd go/nethttp && go run .`                       |
| **TS**      | Express              | ✅ verified | `cd typescript/express && npm i && npm start`     |
| TS          | Fastify              | ✅ verified | `cd typescript/fastify && npm i && npm start`     |
| TS          | Koa                  | ✅ verified | `cd typescript/koa && npm i && npm start`         |
| TS          | Next.js              | ⚙️ build-only | `cd typescript/nextjs && npm i && npm run build` |
| TS          | Supabase Edge        | ⚙️ syntax-only | requires Supabase CLI / Deno runtime             |
| **JS**      | Express              | ✅ verified | `cd javascript/express && npm i && node .`        |
| JS          | Fastify              | ✅ verified | `cd javascript/fastify && npm i && node .`        |
| **Python**  | FastAPI              | ✅ verified | `cd python/fastapi && pip install -r requirements.txt && uvicorn app:app` |
| Python      | Flask                | ✅ verified | `cd python/flask && pip install -r requirements.txt && python app.py` |
| Python      | Django               | ⚙️ build-only | `cd python/django && pip install -r requirements.txt && python manage.py runserver` |
| Python      | Starlette            | ✅ verified | `cd python/starlette && pip install -r requirements.txt && uvicorn app:app` |
| **PHP**     | Laravel              | 🧩 scaffold | `cd php/laravel && composer install && php artisan serve` |
| PHP         | WordPress            | 🧩 scaffold | drop into a WP plugin folder                      |
| PHP         | Plain PHP            | ✅ verified | `cd php/plain && composer install && php -S 0.0.0.0:8080 router.php` |
| **Ruby**    | Rails                | 🧩 scaffold | `cd ruby/rails && bundle && rails server`         |
| Ruby        | Sinatra              | ✅ verified | `cd ruby/sinatra && bundle && bundle exec rackup` |
| Ruby        | Hanami               | 🧩 scaffold | `cd ruby/hanami && bundle && bundle exec hanami server` |
| Ruby        | Roda                 | ✅ verified | `cd ruby/roda && bundle && bundle exec rackup`    |
| **Rust**    | Actix-web            | ✅ verified | `cd rust/actix-web && cargo run`                  |
| Rust        | Axum                 | ✅ verified | `cd rust/axum && cargo run`                       |
| Rust        | Rocket               | ✅ verified | `cd rust/rocket && cargo run`                     |
| Rust        | Warp                 | ✅ verified | `cd rust/warp && cargo run`                       |
| Rust        | Tide                 | ✅ verified | `cd rust/tide && cargo run`                       |
| Rust        | Loco                 | ⚙️ build-only | `cd rust/loco && cargo build` (CLI scaffold)     |
| Rust        | Poem                 | ✅ verified | `cd rust/poem && cargo run`                       |
| Rust        | Salvo                | ✅ verified | `cd rust/salvo && cargo run`                      |
| **C#**      | ASP.NET Core         | ✅ verified | `cd csharp/aspnetcore && dotnet run`              |
| C#          | Azure Functions      | ⚙️ build-only | requires Azure Functions Core Tools             |
| C#          | ASP.NET Web API      | ⚙️ build-only | requires .NET Framework / IIS Express           |
| **Dart**    | Shelf                | ✅ verified | `cd dart/shelf && dart pub get && dart run bin/server.dart` |
| Dart        | Dart Frog            | 🧩 scaffold | `cd dart/dart-frog && dart_frog dev`              |
| Dart        | Conduit              | 🧩 scaffold | `cd dart/conduit && dart pub get && dart run bin/main.dart` |
| Dart        | Alfred               | ✅ verified | `cd dart/alfred && dart pub get && dart run bin/server.dart` |
| Dart        | Serverpod            | 🧩 scaffold | requires Serverpod CLI                            |
| Dart        | Appwrite Functions   | ⚙️ syntax-only | requires Appwrite Dart runtime                  |
| Dart        | Firebase Functions   | ⚙️ syntax-only | experimental — requires Firebase CLI + Dart Functions opt-in |

### Status legend

- **✅ verified** — App boots locally and serves the three smoke-test routes successfully.
- **⚙️ build-only** — App compiles / type-checks but cannot be smoke-tested without extra runtime tools that aren't in the dev environment.
- **🧩 scaffold** — Source files are in place and the integration is wired correctly, but the framework expects its own CLI to generate the surrounding project (Rails, Hanami, Serverpod, etc.). The middleware wiring is the only file we own.
- **❌ broken** — Something is wrong. (None right now.)

---

## What every demo exposes

To keep the matrix sane every app exposes the **same three routes**:

| Method | Path           | What it does                                                                 |
|--------|----------------|------------------------------------------------------------------------------|
| `GET`  | `/`            | Returns `{"ok":true,"framework":"<name>"}` — proof the server is alive.       |
| `GET`  | `/api/todos`   | Returns a hardcoded list of two todos.                                       |
| `POST` | `/api/todos`   | Accepts `{"text":"..."}` JSON. Returns `{"id":N,"text":...,"completed":false}`. **This is the route the SDK's middleware sees and inspects for XSS / SQLi.** |

### How to actually exercise the SDK

```bash
# Healthy request — should be allowed
curl -i http://localhost:PORT/api/todos

# Malicious request — Argos should block it with 403 + X-Argos-Verdict: BLOCK
curl -i -X POST http://localhost:PORT/api/todos \
  -H 'content-type: application/json' \
  -d '{"text":"<script>alert(1)</script>"}'
```

Every app uses `ARGOS_API_KEY` env var (with a hardcoded fallback for local
development). Override before booting if you want to point at your real env:

```bash
export ARGOS_API_KEY="argus_env_..."
```

---

## Directory layout

```
sdk/test/
├── README.md                     # This file
├── go/
│   ├── gin/, echo/, fiber/, chi/, nethttp/    # one app each
├── typescript/
│   ├── express/, fastify/, koa/, nextjs/, supabase/
├── javascript/
│   ├── express/, fastify/
├── python/
│   ├── fastapi/, flask/, django/, starlette/
├── php/
│   ├── laravel/, wordpress/, plain/
├── ruby/
│   ├── rails/, sinatra/, hanami/, roda/
├── rust/
│   ├── actix-web/, axum/, rocket/, warp/, tide/, loco/, poem/, salvo/
├── csharp/
│   ├── aspnetcore/, azurefunctions/, aspnet/
└── dart/
    ├── shelf/, dart-frog/, conduit/, alfred/, serverpod/, appwrite/, firebase/
```

Each leaf folder is a self-contained minimal project: source file, build
config (`go.mod` / `package.json` / `requirements.txt` / `Gemfile` /
`Cargo.toml` / `.csproj` / `pubspec.yaml`), and instructions in the matrix
above.

---

## Verification log

The "✅ verified" entries above were confirmed by booting each app on a free
local port and curl-ing the three smoke-test routes. See the section
[**Full verification log**](./VERIFICATION.md) for the exact commands run and
the HTTP responses observed.
