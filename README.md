# Santé

Santé is an academic software project that uses an OpenAI language model to answer general health questions. It provides account registration and login, a health profile, and a short conversational history. Users can choose to include their profile as context for an individual reply.

Santé uses Python 3.13, Django 5.2 LTS, SQLite, the OpenAI Python SDK, and Django templates. The `patient_project/` package contains configuration and entry points, and `patient_app/` contains routes, models, migrations, forms, views, and tests. Page templates and static assets live in `templates/` and `static/`.

## Local setup

Use Python 3.13 and run these commands from the repository root in a POSIX shell.

```sh
git clone https://github.com/abdullahparvin/patient_exp_sante.git
cd patient_exp_sante
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
umask 077
cp .env.example .env
```

Edit `.env` and set `DJANGO_SECRET_KEY` to the output of `python -c 'import secrets; print(secrets.token_urlsafe(48))'`. Keep the same key between local runs. Supply a newly issued `OPENAI_API_KEY` if you want to use chat.

Load the configuration into your shell, apply the migrations, and start Django.

```sh
set -a
. ./.env
set +a
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000/` and register an account. Registration opens the health profile form. Save the profile to open chat. To use the Django admin at `/admin/`, create a local admin account with `python manage.py createsuperuser`.

| Variable | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Required random signing key, at least 50 characters. |
| `DJANGO_DEBUG` | Set to `1` for local HTTP development. The default enables HTTPS redirects, secure session and CSRF cookies, and HSTS. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names. Outside debug mode, explicit hosts are required. |
| `DJANGO_DB_PATH` | Optional SQLite file path. Defaults to `db.sqlite3` in the repository root. |
| `OPENAI_API_KEY` | Required for AI replies. The rest of the local app can run without it. |
| `OPENAI_MODEL` | Chat Completions model available to your API account. Defaults to `gpt-4o-mini`. |

Use a fresh database for development. If an older checkout has a `db.sqlite3`, protect it as sensitive data. Set `DJANGO_DB_PATH` to a separate, private location if you want to use a fresh database alongside it. Django's development server is for local use.

## Testing

Load the environment as above, then run:

```sh
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run
python -m pip check
```

The tests create a separate database and mock OpenAI calls. They cover authentication, profile ownership, CSRF, conversation isolation, prompt contents, input validation, and provider errors.

## Privacy and limitations

Profiles and recent chat history are stored in the local SQLite database. Chat keeps up to six exchanges per signed-in browser session. Normal logout clears the session. Expired session rows may remain on disk until `python manage.py clearsessions` runs. Protect the database and its backups.

OpenAI receives your question and recent chat messages. Selecting the profile checkbox also sends your age, sex, and self-reported conditions for that reply. The generated reply can repeat those details, and recent replies become context for follow-up questions. Santé does not collect your name or location in new profiles. Older databases may still contain those fields. Use fictional data for demos and leave identifying details out of questions and health conditions.

Santé provides general information. Replies can be inaccurate and cannot provide a diagnosis or replace a qualified clinician. For emergencies, contact local emergency services. This project has no clinical validation, and public operation would require additional privacy, abuse-prevention, and deployment controls.

## Attribution

Original project by Abdullah Parvin (`abdullahparvin`).
