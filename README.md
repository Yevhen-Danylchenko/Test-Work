# 🚀 Як запустити проєкт у Docker

## 1. Побудувати образ
У корені проєкту (де лежить Dockerfile) виконай:
bash

docker build -t my-python-app .

## 2. Запустити контейнер

docker run --rm my-python-app

## 3. Запуск тестів
Якщо потрібно прогнати тести всередині контейнера:

docker run --rm my-python-app pytest
