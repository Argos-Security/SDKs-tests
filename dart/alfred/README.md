# Alfred — native Argos middleware

Run: `dart pub get && dart run bin/server.dart`.

Alfred exposes `dart:io` `HttpRequest`s. The Argos middleware drains the body
once and caches it; handlers read it with `argosBody(req)`.
