# Laravel — native Argos middleware

A minimal Laravel 12 application. The Argos service provider is auto-discovered
from the path repository, and `bootstrap/app.php` prepends
`Argos\Middleware\Laravel\ArgosMiddleware` to the global stack.

Run by hand:

```bash
composer install
PORT=18142 \
ARGOS_API_KEY=argos_test_key_local \
ARGOS_BASE_URL=http://127.0.0.1:19700 \
SESSION_DRIVER=file CACHE_STORE=file QUEUE_CONNECTION=sync \
APP_KEY='base64:MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=' \
php artisan serve --host=127.0.0.1 --port=$PORT
```

Routes: `GET /`, `GET /api/todos`, `POST /api/todos` (in `routes/web.php` and
`routes/api.php`). CI additionally asserts that an XSS body receives
`403 + X-Argos-Verdict`.
