import express from 'express';
import { ArgosClient, createExpressMiddleware } from 'argos-sdk';

interface Todo { id: number; text: string; completed: boolean; }

const todos: Todo[] = [
  { id: 1, text: 'Learn TypeScript', completed: false },
  { id: 2, text: 'Integrate Argos', completed: true },
];
let nextId = 3;

const apiKey = process.env.ARGOS_API_KEY ?? 'argus_env_f52569707c0778c53a85203022e59a95';
const baseURL = process.env.ARGOS_BASE_URL ?? 'https://api.argossecops.com';
const client = new ArgosClient({ apiKey, baseURL });

const app = express();
app.use(express.json());
// The linked SDK's published types use @types/express v5 while this demo
// intentionally runs Express 4; the handler contract is identical at runtime.
app.use(createExpressMiddleware(client, { mode: 'sync' }) as any);

app.get('/', (_req, res) => res.json({ ok: true, framework: 'express' }));
app.get('/api/todos', (_req, res) => res.json(todos));
app.post('/api/todos', (req, res) => {
  const text = (req.body?.text ?? '') as string;
  const todo = { id: nextId++, text, completed: false };
  todos.push(todo);
  res.json(todo);
});

const port = Number(process.env.PORT ?? 18101);
app.listen(port, () => console.log(`[express] http://localhost:${port}`));
