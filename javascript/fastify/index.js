import Fastify from 'fastify';
import { ArgosClient, argusFastify } from 'argos-sdk';

const todos = [
  { id: 1, text: 'Learn JS', completed: false },
  { id: 2, text: 'Integrate Argos', completed: true },
];
let nextId = 3;

const apiKey = process.env.ARGOS_API_KEY || 'argus_env_f52569707c0778c53a85203022e59a95';
const baseURL = process.env.ARGOS_BASE_URL ?? 'https://api.argossecops.com';
const client = new ArgosClient({ apiKey, baseURL });

const app = Fastify({ logger: false });
await app.register(argusFastify, { client, mode: 'sync' });

app.get('/', async () => ({ ok: true, framework: 'fastify-js' }));
app.get('/api/todos', async () => todos);
app.post('/api/todos', async (req) => {
  const todo = { id: nextId++, text: req.body?.text || '', completed: false };
  todos.push(todo);
  return todo;
});

const port = Number(process.env.PORT || 18202);
await app.listen({ host: '0.0.0.0', port });
console.log(`[js-fastify] http://localhost:${port}`);
