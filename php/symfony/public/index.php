<?php

use App\ArgosSubscriber;
use Argos\Client\ArgosClient;
use Argos\Client\ArgosConfig;
use Symfony\Component\EventDispatcher\EventDispatcher;
use Symfony\Component\HttpFoundation\JsonResponse;
use Symfony\Component\HttpFoundation\Request;
use Symfony\Component\HttpFoundation\Response;
use Symfony\Component\HttpKernel\Controller\ControllerResolver;
use Symfony\Component\HttpKernel\HttpKernel;
use Symfony\Component\HttpKernel\HttpKernelInterface;

require_once __DIR__ . '/../vendor/autoload.php';

$apiKey = getenv('ARGOS_API_KEY') ?: 'argus_env_f52569707c0778c53a85203022e59a95';
$baseUrl = getenv('ARGOS_BASE_URL') ?: 'https://api.argossecops.com';

$client = new ArgosClient(new ArgosConfig($apiKey, null, $baseUrl));

$todos = [
    ['id' => 1, 'text' => 'Learn Symfony', 'completed' => false],
    ['id' => 2, 'text' => 'Integrate Argos', 'completed' => true],
];
$nextId = 3;

$dispatcher = new EventDispatcher();
$dispatcher->addSubscriber(new ArgosSubscriber($client));

$kernel = new HttpKernel($dispatcher, new ControllerResolver());

$request = Request::createFromGlobals();

$path = $request->getPathInfo();
$method = $request->getMethod();

$controller = static function (Request $request) use ($path, $method, &$todos, &$nextId): Response {
    if ($method === 'GET' && $path === '/') {
        return new JsonResponse(['ok' => true, 'framework' => 'symfony']);
    }
    if ($method === 'GET' && $path === '/api/todos') {
        return new JsonResponse($todos);
    }
    if ($method === 'POST' && $path === '/api/todos') {
        $body = json_decode($request->getContent() ?: '{}', true) ?: [];
        $todo = ['id' => $nextId++, 'text' => $body['text'] ?? '', 'completed' => false];
        $todos[] = $todo;
        return new JsonResponse($todo);
    }
    return new JsonResponse(['error' => 'not_found'], 404);
};

$request->attributes->set('_controller', $controller);
$request->attributes->set('_route', 'demo');

$response = $kernel->handle($request, HttpKernelInterface::MAIN_REQUEST);
$response->headers->set('X-Argos-Verdict', (string) ($request->attributes->get('argos_verdict') ?? 'ALLOW'));
$response->send();
