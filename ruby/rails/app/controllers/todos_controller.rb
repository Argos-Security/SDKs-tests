class TodosController < ApplicationController
  skip_forgery_protection

  TODOS = [
    { id: 1, text: "Learn Rails", completed: false },
    { id: 2, text: "Integrate Argos", completed: true }
  ]
  NEXT_ID = [3]

  def index
    render json: { ok: true, framework: "rails" }
  end

  def list
    render json: TODOS
  end

  def create
    body = request.request_parameters
    todo = { id: NEXT_ID[0], text: body["text"].to_s, completed: false }
    NEXT_ID[0] += 1
    TODOS << todo
    render json: todo
  end
end
