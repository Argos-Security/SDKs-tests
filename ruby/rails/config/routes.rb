Rails.application.routes.draw do
  get "up" => "rails/health#show", as: :rails_health_check

  root "todos#index"
  get  "api/todos" => "todos#list"
  post "api/todos" => "todos#create"
end
