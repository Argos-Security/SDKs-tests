<?php

namespace App;

use Argos\Client\ArgosClient;
use Symfony\Component\EventDispatcher\EventSubscriberInterface;
use Symfony\Component\HttpFoundation\JsonResponse;
use Symfony\Component\HttpKernel\Event\RequestEvent;
use Symfony\Component\HttpKernel\KernelEvents;

/**
 * Thin Symfony HttpKernel adapter around the PHP SDK client.
 *
 * The PHP SDK ships native Laravel/WordPress/PlainPHP middleware but no
 * Symfony subscriber.  This class is the documented bridge: it runs on
 * kernel.request, sends the same payload shape as the other SDK adapters,
 * and short-circuits with 403 when the SDK returns BLOCK.
 */
final class ArgosSubscriber implements EventSubscriberInterface
{
    public function __construct(private readonly ArgosClient $client)
    {
    }

    public static function getSubscribedEvents(): array
    {
        return [KernelEvents::REQUEST => ['onKernelRequest', 100]];
    }

    public function onKernelRequest(RequestEvent $event): void
    {
        if (!$event->isMainRequest()) {
            return;
        }

        $request = $event->getRequest();
        $headers = [];
        foreach ($request->headers->all() as $name => $values) {
            $headers[$name] = (string) ($values[0] ?? '');
        }

        $payload = [
            'event' => [
                'type' => 'http_request',
                'method' => $request->getMethod(),
                'path' => $request->getPathInfo(),
                'timestamp' => gmdate('Y-m-d\TH:i:s\Z'),
            ],
            'actor' => [
                'user_id' => $request->headers->get('x-user-id') ?? 'anonymous',
                'ip' => $request->getClientIp() ?: '127.0.0.1',
                'ua' => (string) $request->headers->get('user-agent', ''),
            ],
            'data' => [
                'headers' => (object) $headers,
                'query' => (object) $request->query->all(),
                'body' => $request->getContent(),
                'content_length' => (int) $request->headers->get('content-length', 0),
                'is_ajax' => $request->isXmlHttpRequest()
                    || str_contains((string) $request->headers->get('accept'), 'application/json'),
            ],
        ];

        $metadata = [
            'source' => 'middleware-symfony-sync',
            'client_ip' => $request->getClientIp() ?: '127.0.0.1',
            'schema_version' => '2',
        ];

        try {
            $verdict = $this->client->ingest($payload, $metadata);
            if ($verdict->isBlocked()) {
                $reason = $verdict->decision?->reason ?: 'Request blocked by Argos';
                $response = new JsonResponse(['error' => 'blocked', 'reason' => $reason], 403);
                $response->headers->set('X-Argos-Verdict', 'BLOCK');
                $response->headers->set('X-Argos-Reason', $reason);
                $event->setResponse($response);
                return;
            }
            $event->getRequest()->attributes->set('argos_verdict', $verdict->signal ?? 'ALLOW');
        } catch (\Throwable $e) {
            // Fail open, matching every other Argos middleware.
            error_log('[Argos] Symfony ingest failed, allowing request: ' . $e->getMessage());
        }
    }
}
