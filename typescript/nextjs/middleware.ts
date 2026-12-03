import { ArgosClient } from 'argos-sdk/client';
import { createNextMiddleware } from 'argos-sdk/middleware/next';

const client = new ArgosClient({
  apiKey: process.env.ARGOS_API_KEY ?? 'argus_env_f52569707c0778c53a85203022e59a95',
  baseURL: process.env.ARGOS_BASE_URL ?? 'https://api.argossecops.com',
});

export default createNextMiddleware({ client: client as any, mode: 'sync' });

export const config = {
  // The SDK imports Node's `net` module (IP parsing), so this middleware must
  // run on the Node.js runtime, not Edge.
  runtime: 'nodejs',
  matcher: ['/((?!_next/static|_next/image|favicon.ico).*)'],
};
