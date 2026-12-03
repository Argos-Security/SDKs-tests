# Spring WebMVC — interceptor + servlet filter

A Spring MVC application on embedded Tomcat. It exercises both SDK adapters:

* `ArgosServletFilter` wraps the request so the body can be inspected.
* `ArgosSpringInterceptor` runs in the Spring handler chain.

The SDK is resolved from the sibling repository with a Gradle composite build
(`includeBuild("../../../argos-java")`), so nothing is published.

Run by hand:

```bash
./gradlew build -x test
PORT=18191 \
ARGOS_API_KEY=argos_test_key_local \
ARGOS_BASE_URL=http://127.0.0.1:19700 \
./gradlew run
```

Routes: `GET /`, `GET /api/todos`, `POST /api/todos` in
`TodoController.java`.
