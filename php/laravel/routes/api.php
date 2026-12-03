<?php

use Illuminate\Support\Facades\Route;

$todos = [
    ['id' => 1, 'text' => 'Learn Laravel', 'completed' => false],
    ['id' => 2, 'text' => 'Integrate Argos', 'completed' => true],
];
$nextId = 3;

Route::get('/todos', function () use (&$todos) {
    return response()->json($todos);
});

Route::post('/todos', function () use (&$todos, &$nextId) {
    $body = request()->json()->all();
    $todo = ['id' => $nextId++, 'text' => $body['text'] ?? '', 'completed' => false];
    $todos[] = $todo;
    return response()->json($todo);
});
