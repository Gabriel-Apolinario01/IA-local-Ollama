# IA Local with Ollama

A local browser chat built with Flask, SQLite, and Meta Llama 3 through Ollama. The Portuguese interface lets you create, reopen, filter, rename, and delete conversations. Chat history persists between runs.

## Run locally on Windows

You need Python 3 with `venv` and `pip` and [Ollama for Windows](https://ollama.com/download/windows). The first setup needs internet access to install dependencies and download the [Llama 3 model](https://ollama.com/library/llama3).

Open Ollama and run the following commands in PowerShell.

```powershell
ollama pull llama3
ollama ls
```

Confirm the list includes `llama3:latest`. On Windows, the Ollama desktop app normally starts the API at `http://localhost:11434`. If you installed only the CLI and there is no service running, start `ollama serve` in a separate terminal. [Ollama Windows documentation](https://docs.ollama.com/windows)

For a clean demo, put only [app.py](app.py) and the [templates directory](templates) in a new working folder. Keep the HTML files under `templates/`. Open PowerShell in that folder.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install Flask requests
```

The current [`requirements.txt`](requirements.txt) omits Flask and lists the `ollama` Python package. The app uses Flask and Requests directly, and Python provides `sqlite3`.

Start with an empty working directory for data. The app creates its own SQLite database on startup. Run this command from the folder containing `app.py`.

```powershell
.\.venv\Scripts\python.exe -m flask --app app --no-debug run --host 127.0.0.1 --port 5000
```

Open <http://127.0.0.1:5000> and sign in with a made-up name and a throwaway password. The app opens a conversation automatically. Enter `Suggest three names for a fictional coffee shop` and select **Enviar**. The page shows the prompt and reply after Ollama finishes generating. Reload the page to confirm the exchange is stored. Use **Ctrl+C** in the Flask terminal to stop the web app.

## How it works

- [`app.py`](app.py) handles the browser requests and reads each conversation from SQLite. On each submission, it builds a text prompt from the saved history and the new question, then sends it to Ollama's local [`POST /api/generate` endpoint](https://docs.ollama.com/api/generate).
- The app requests `llama3` with streaming disabled, waits for the full reply, and saves the question and answer in `banco.db`.
- [`templates/login.html`](templates/login.html) renders the sign-in form. [`templates/index.html`](templates/index.html) renders the chat and filters the conversation list in the browser.

The model tag is set in `app.py`. To use a different local text model, pull its tag with `ollama pull <model-tag>`, change the `"model"` value in `app.py`, and restart Flask. Response time depends on available hardware and conversation length. The app resends the full saved transcript on each turn, so long conversations can exceed the model's context window. If a submission fails or stalls, confirm Ollama is running and `ollama ls` shows the selected tag. The current request has no explicit timeout or dedicated error message for Ollama failures.

## Local use and data

Keep this classroom prototype on the loopback address for single-user testing. Flask sends prompts and prior turns to the local Ollama instance. The demo login does not provide reliable isolation between users. Local data is stored in plaintext. Use synthetic prompts and disposable credentials only. Keep database files out of commits and use the command above to leave debug mode off.

Created by Gabriel Apolinário.
