# Shelf — native Argos middleware

Run: `dart pub get && dart run bin/server.dart`.

The pipeline is `createShelfMiddleware(client, mode: MiddlewareMode.sync)`
followed by a `shelf_router` router. The middleware buffers the body so the
POST handler can still parse it.
