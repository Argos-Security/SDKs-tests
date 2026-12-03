import Fastify from 'fastify';
import { ArgosClient, argusFastify } from 'argos-sdk';

interface Todo { id: number; text: string; completed: boolean; }

const todos: Todo[] = [
  { id: 1, text: 'Learn TS', completed: false },
  { id: 2, text: 'Integrate Argos', completed: true },
];
let nextId = 3;

const apiKey = process.env.ARGOS_API_KEY ?? 'argus_env_f52569707c0778c53a85203022e59a95';
const baseURL = process.env.ARGOS_BASE_URL ?? 'https://api.argossecops.com';
const client = new ArgosClient({ apiKey, baseURL });

const app = Fastify({ logger: false });

// The SDK's published plugin type is built against a slightly different
// Fastify type-provider default; the runtime contract is identical.
await app.register(argusFastify as any, { client, mode: 'sync' });

app.get('/', async () => ({ ok: true, framework: 'fastify' }));
app.get('/api/todos', async () => todos);
app.post('/api/todos', async (req) => {
  const text = (req.body as any)?.text ?? '';
  const todo = { id: nextId++, text, completed: false };
  todos.push(todo);
  return todo;
});

const port = Number(process.env.PORT ?? 18102);
await app.listen({ host: '0.0.0.0', port });
console.log(`[fastify] http://localhost:${port}`);
