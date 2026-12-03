# Rails — Railtie auto-wiring

A minimal Rails 8 application. The Argos gem is loaded with `require: "argos"`
so its Railtie runs. `config/application.rb` sets `config.argos` before Rails
initializers execute; the Railtie then inserts `Argos::Middleware` into the
stack.

Run by hand:

```bash
bundle install
PORT=18153 \
ARGOS_API_KEY=argos_test_key_local \
ARGOS_BASE_URL=http://127.0.0.1:19700 \
RAILS_ENV=development \
bin/rails server -b 127.0.0.1 -p $PORT
```

Routes live in `config/routes.rb`; the controller is
`app/controllers/todos_controller.rb`. CI asserts the three routes and the XSS
block.
