# Symfony — HttpKernel adapter

The Argos PHP SDK ships native middleware for Laravel, WordPress and Plain PHP.
It does **not** ship a Symfony bundle/subscriber, so this demo contains the
small adapter (`src/ArgosSubscriber.php`) that a Symfony application would use.
It runs on `kernel.request`, sends the same event packet as the native
middleware, and short-circuits with `403` + `X-Argos-Verdict: BLOCK` on a BLOCK
verdict.

Run it by hand:

```bash
composer install
ARGOS_BASE_URL=http://127.0.0.1:19700 \
  php -S 127.0.0.1:18143 -t public public/index.php
```
