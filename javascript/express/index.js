import express from 'express';
import { ArgosClient, createExpressMiddleware } from 'argos-sdk';

const todos = [
  { id: 1, text: 'Learn JS', completed: false },
  { id: 2, text: 'Integrate Argos', completed: true },
];
let nextId = 3;

const apiKey = process.env.ARGOS_API_KEY || 'argus_env_f52569707c0778c53a85203022e59a95';
const baseURL = process.env.ARGOS_BASE_URL ?? 'https://api.argossecops.com';
const client = new ArgosClient({ apiKey, baseURL });

const app = express();
app.use(express.json());
app.use(createExpressMiddleware(client, { mode: 'sync' }));

app.get('/', (_req, res) => res.json({ ok: true, framework: 'express-js' }));
app.get('/api/todos', (_req, res) => res.json(todos));
app.post('/api/todos', (req, res) => {
  const todo = { id: nextId++, text: req.body?.text || '', completed: false };
  todos.push(todo);
  res.json(todo);
});

const port = Number(process.env.PORT || 18201);
app.listen(port, () => console.log(`[js-express] http://localhost:${port}`));
