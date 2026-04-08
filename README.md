# Todo API Demo

簡易待辦事項 REST API，使用 Flask + SQLite。

## 安裝

```bash
uv venv && source .venv/bin/activate
uv pip install -r requirements.txt
```

## 執行

```bash
python app.py
```

## API 端點

| 方法 | 路徑 | 說明 |
|------|------|------|
| GET | /todos | 列出所有待辦事項 |
| POST | /todos | 新增待辦事項 |
| PUT | /todos/:id | 更新待辦事項 |
| DELETE | /todos/:id | 刪除待辦事項 |
