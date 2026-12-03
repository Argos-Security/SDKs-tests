package com.argos.test.spring;

import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.*;

import java.util.*;

@RestController
public class TodoController {
    private final List<Map<String, Object>> todos = new ArrayList<>(List.of(
            Map.of("id", 1, "text", "Learn Spring", "completed", false),
            Map.of("id", 2, "text", "Integrate Argos", "completed", true)
    ));
    private int nextId = 3;

    @GetMapping(value = "/", produces = MediaType.APPLICATION_JSON_VALUE)
    public Map<String, Object> index() {
        return Map.of("ok", true, "framework", "spring");
    }

    @GetMapping(value = "/api/todos", produces = MediaType.APPLICATION_JSON_VALUE)
    public List<Map<String, Object>> list() {
        return todos;
    }

    @PostMapping(value = "/api/todos", consumes = MediaType.APPLICATION_JSON_VALUE,
            produces = MediaType.APPLICATION_JSON_VALUE)
    public Map<String, Object> create(@RequestBody(required = false) Map<String, Object> body) {
        Map<String, Object> todo = new LinkedHashMap<>();
        todo.put("id", nextId++);
        todo.put("text", body == null ? "" : body.getOrDefault("text", ""));
        todo.put("completed", false);
        todos.add(todo);
        return todo;
    }
}
