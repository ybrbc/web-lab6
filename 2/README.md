# Лабораторная работа № 6 — задание 2

Frontend на Vue.js для backend поиска статей arXiv и перевода аннотации выбранной статьи.
Backend из задания 1 сохранён в этом архиве. Используется Vue 3, Composition API и однофайловый компонент `<script setup>` согласно [официальному руководству Vue](https://vuejs.org/guide/introduction.html).

## Возможности

- Поиск статей arXiv по названию.
- Отображение до 10 результатов: заголовок, авторы, дата и ссылка на публикацию.
- Выбор конкретной статьи из списка.
- Просмотр оригинальной аннотации выбранной статьи.
- Перевод по нажатию кнопки. Во время поиска перевод не запускается и не отправляется для остальных статей.
- Отображение оригинала и перевода рядом в одной панели.
- Состояния загрузки, пустого результата и ошибок API.

## Запуск

Нужны Python 3.11+ и Node.js версии `^22.18.0` или `>=24.12.0`.

### 1. Запустить backend

В первом терминале из каталога `2`:

```bash
uv sync
uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Запустить Vue frontend

Во втором терминале:

```bash
cd frontend
npm install
npm run dev
```

Открыть адрес, показанный Vite (по умолчанию <http://127.0.0.1:5173>).

В режиме разработки Vite перенаправляет `/api` на backend `http://127.0.0.1:8000`.
Если backend запущен на другом адресе, измените `target` в `frontend/vite.config.js`.

## Сборка frontend

Из каталога `frontend`:

```bash
npm run build
npm run preview
```

При публикации frontend отдельно от backend задайте `VITE_API_BASE_URL` перед сборкой, например:

```bash
VITE_API_BASE_URL=http://127.0.0.1:8000 npm run build
```

Backend разрешает CORS-запросы от отдельного frontend.

## Как устроен обмен данными

1. При отправке формы frontend вызывает `GET /api/arxiv/search?query=...`.
2. Backend возвращает список статей с полями `title`, `authors`, `published`, `link`, `summary`.
3. При выборе статьи frontend показывает её `summary`. Перевод автоматически не вызывается.
4. Только после нажатия «Перевести аннотацию» frontend вызывает `POST /api/arxiv/translate` и передаёт `{"abstract": "..."}`.
5. Backend разбивает выбранную аннотацию на фрагменты до 500 символов по границам слов и возвращает `translated_text`.

## Проверка backend

Из каталога `2`:

```bash
uv sync --extra test
uv run python -m unittest discover -s tests
```

Проверка Vue frontend:

```bash
cd frontend
npm run build
```
