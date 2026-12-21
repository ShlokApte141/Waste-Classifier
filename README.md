# ♻️ Waste Classifier

Upload a photo of a piece of waste and the app tells you if it is **organic** (wet / compost
bin) or **recyclable** (dry recycling bin). Streamlit web page + FastAPI backend + Docker.

| Part     | Technology                                                           |
|----------|----------------------------------------------------------------------|
| Model    | Keras CNN (4 conv blocks, 128x128 input), 91% test accuracy         |
| Backend  | FastAPI + Uvicorn, rotating log `logs/app.log`                       |
| Frontend | Streamlit: accounts, Classifier, History, Logbook, Quiz, AI Assistant |
| Chatbot  | Google Gemini API, answers from `frontend/dataset_info.md` + your history|
| Packaging| Docker Compose                                                       |

## Run it
1. Install and start Docker Desktop (wait for "Engine running").
2. If an older version is running, run `docker compose down` in its folder first
   (ports 8000 and 8501 must be free).
3. For the AI Assistant, copy `.env.example` to `.env` and set `GEMINI_API_KEY=` (free key at
   https://aistudio.google.com/apikey). Everything else works without it.
4. In this folder run:
   ```
   docker compose up --build
   ```
   The first build takes 5 to 10 minutes (TensorFlow is big). Wait for `API ready`.
5. Open **http://localhost:8501** (type it yourself; do not click the `0.0.0.0` links).

Stop with `Ctrl+C` then `docker compose down`.

| What         | Address                      |
|--------------|------------------------------|
| App          | http://localhost:8501        |
| API docs     | http://localhost:8000/docs   |
| Health check | http://localhost:8000/health |

## Pages (sidebar navigation)
Sign in, create an account, use the **demo account** (`demo` / `demo1234`) or continue as a guest.
Each account has its own history and logbook in `data/history.db` (included, with the demo account and a few placeholder records you can clear). Passwords are stored as salted
PBKDF2-SHA256 hashes. Guests can classify, quiz and chat, but nothing is saved.

- **Dashboard**: your totals, class split and model status at a glance.
- **Classifier**: upload or camera, quick test specimens, class, confidence bar, low-confidence
  banner (under 75%), probability breakdown, tips and key traits, and a *Save sighting* form.
  If the API is unreachable it falls back to a clearly marked demo result.
- **History**: your predictions with search, class and confidence filters, thumbnails, delete
  one or all, and JSON export / import.
- **Sorting Logbook**: your saved sightings (location, note, badges), add or remove entries.
- **Sorting Quiz**: clue, four choices, instant feedback, score and streak.
- **AI Assistant**: Gemini chat that knows the current prediction, your history and
  `frontend/dataset_info.md`. Needs `GEMINI_API_KEY` in `.env`.

The specimen buttons use simple drawings. Put real photos named `banana.jpg`, `bottle.jpg`,
`box.jpg` and `wrapper.jpg` in `frontend/samples/` to use them instead.

## API
| Method | Path             | Description                              |
|--------|------------------|------------------------------------------|
| GET    | `/health`        | 200 when the model is loaded, else 503   |
| POST   | `/predict`       | One image (`file`)                       |
| POST   | `/predict/batch` | Up to 10 images (`files`)                |

Errors: 400 empty file, 413 too large (over 5 MB), 422 not an image.

```
curl -F "file=@my_photo.jpg" http://localhost:8000/predict
```

## Configuration (`.env`)
| Variable            | Default              | Meaning                          |
|---------------------|----------------------|----------------------------------|
| `CLASS_NAMES`       | `Organic,Recyclable` | `[output < threshold, >= threshold]` (notebook: organic=0) |
| `THRESHOLD`         | `0.5`                | Decision threshold               |
| `MAX_UPLOAD_MB`     | `5`                  | Per-file size limit              |
| `LOG_LEVEL`         | `INFO`               | Log detail                       |
| `GEMINI_API_KEY`    | empty                | Turns on the AI Assistant        |
| `CHAT_MODEL`        | `gemini-3.8-flash`   | Gemini model for the assistant   |

## How the model is loaded
The notebook saved the weights only (`best_weights.h5`, Keras 2.10 format). The backend
rebuilds the same layers in `backend/app/model.py` and loads those weights. The 1/255 scaling
is part of the model, so the backend does not scale pixels itself.

## Tests
```
pip install -r backend/requirements-ci.txt
cd backend && python -m pytest -q
```
No TensorFlow needed: the tests use a fake classifier.

## Notes
- The model only knows two classes, so it always answers one of them.
- The API has no authentication: do not expose port 8000 to the internet.
- Edit `frontend/dataset_info.md` to change what the chatbot knows.
