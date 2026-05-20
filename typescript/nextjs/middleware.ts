// Next.js requires the Argos middleware at the project root (or in src/).
// In a real project, the file MUST be named exactly `middleware.ts`.
import { ArgosClient, createNextMiddleware } from 'argos-sdk';

const apiKey = process.env.ARGOS_API_KEY ?? 'argus_env_f52569707c0778c53a85203022e59a95';
const client = new ArgosClient({ apiKey });

export default createNextMiddleware({ client, mode: 'sync' });

// Optional: which paths the middleware runs on.
export const config = {
  matcher: ['/api/:path*'],
};
