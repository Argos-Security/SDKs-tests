import 'dart:convert';
import 'dart:io';

import 'package:alfred/alfred.dart';
import 'package:argos_sdk/argos_sdk.dart';

final _todos = <Map<String, dynamic>>[
  {'id': 1, 'text': 'Learn Dart', 'completed': false},
  {'id': 2, 'text': 'Integrate Argos', 'completed': true},
];
var _nextId = 3;

Future<void> main() async {
  final apiKey = Platform.environment['ARGOS_API_KEY'] ??
      'argus_env_f52569707c0778c53a85203022e59a95';
  final baseUrl =
      Platform.environment['ARGOS_BASE_URL'] ?? 'https://api.argossecops.com';
  final port = int.tryParse(Platform.environment['PORT'] ?? '') ?? 18182;

  final client = ArgosClient(ArgosConfig(apiKey: apiKey, baseUrl: baseUrl));
  final app = Alfred(logLevel: LogType.error);

  // Alfred exposes dart:io HttpRequest; the SDK buffers the body and exposes
  // it through argosBody() so the route below can still parse it.
  app.all('*', createAlfredMiddleware(client, mode: MiddlewareMode.sync));

  app.get('/', (req, res) => {'ok': true, 'framework': 'alfred'});

  app.get('/api/todos', (req, res) => _todos);

  app.post('/api/todos', (req, res) {
    final raw = argosBody(req) ?? '{}';
    final body = jsonDecode(raw.isEmpty ? '{}' : raw) as Map<String, dynamic>;
    final todo = <String, dynamic>{
      'id': _nextId++,
      'text': body['text'] ?? '',
      'completed': false,
    };
    _todos.add(todo);
    return todo;
  });

  await app.listen(port, '127.0.0.1');
  print('[alfred] http://127.0.0.1:$port');
}
