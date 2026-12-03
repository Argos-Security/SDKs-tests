import 'dart:convert';
import 'dart:io';

import 'package:argos_sdk/argos_sdk.dart';
import 'package:shelf/shelf.dart';
import 'package:shelf/shelf_io.dart' as io;
import 'package:shelf_router/shelf_router.dart';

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
  final port =
      int.tryParse(Platform.environment['PORT'] ?? '') ?? 18181;

  final client = ArgosClient(ArgosConfig(apiKey: apiKey, baseUrl: baseUrl));

  final router = Router()
    ..get('/', (Request request) {
      return Response.ok(
        jsonEncode({'ok': true, 'framework': 'shelf'}),
        headers: {'content-type': 'application/json'},
      );
    })
    ..get('/api/todos', (Request request) {
      return Response.ok(
        jsonEncode(_todos),
        headers: {'content-type': 'application/json'},
      );
    })
    ..post('/api/todos', (Request request) async {
      final raw = await request.readAsString();
      final body = raw.isEmpty ? <String, dynamic>{} : jsonDecode(raw) as Map<String, dynamic>;
      final todo = <String, dynamic>{
        'id': _nextId++,
        'text': body['text'] ?? '',
        'completed': false,
      };
      _todos.add(todo);
      return Response.ok(
        jsonEncode(todo),
        headers: {'content-type': 'application/json'},
      );
    });

  final handler = const Pipeline()
      .addMiddleware(createShelfMiddleware(client, mode: MiddlewareMode.sync))
      .addHandler(router.call);

  final server = await io.serve(handler, InternetAddress.loopbackIPv4, port);
  print('[shelf] http://${server.address.host}:${server.port}');
}
