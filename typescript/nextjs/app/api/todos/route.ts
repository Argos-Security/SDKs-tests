import { NextRequest, NextResponse } from 'next/server';

const todos = [
  { id: 1, text: 'Learn Next.js', completed: false },
  { id: 2, text: 'Integrate Argos', completed: true },
];
let nextId = 3;

export function GET() {
  return NextResponse.json(todos);
}

export async function POST(request: NextRequest) {
  const body = await request.json().catch(() => ({}));
  const todo = { id: nextId++, text: body.text ?? '', completed: false };
  todos.push(todo);
  return NextResponse.json(todo);
}
