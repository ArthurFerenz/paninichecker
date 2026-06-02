Fifa Checker Web

Local Flask app converted from a Tkinter desktop application.

To run locally:

```bash
# create and activate virtualenv (Windows example)
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

Production (example using gunicorn):

```bash
gunicorn app:app --bind 0.0.0.0:$PORT
```

Note: `users.json` is in `.gitignore` by default to avoid committing user data with password hashes.
# paninichecker
