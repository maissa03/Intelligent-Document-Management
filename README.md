# Intelligent Document Management

A Django and React application for processing PDFs and coordinating document reviews. Employees upload files, managers review assigned work and administrators manage access through Django groups.

## What happens after upload

1. The API reads text from the PDF with PyPDF2. Use a text-based PDF. Scanned images require separate OCR.
2. A DistilBART summarizer produces a short description. A zero-shot BART classifier labels the document as an invoice, contract or report.
3. Django stores the file and metadata. Employees can search their document list. The manager dashboard tracks assigned workflow stages.
4. Optional integrations can sync files to Nextcloud or assign a manager through an experimental reinforcement learning model.

| Component | Location |
| --- | --- |
| Document API, models and workflow logic | `backend/documents/` |
| JWT login and access groups | `backend/users/` |
| React dashboards and API client | `frontend/src/` |
| Optional GraphQL schema and SOAP bridge | `backend/graphql_app/`, `backend/legacy_soap/` |

## Run locally

Use Python 3.11 or 3.12, Node.js 22 and npm. The PowerShell examples start at the repository root. On macOS or Linux, use `python3`, `cp` and `./.venv/bin/python` instead.

### Django API

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Set `DJANGO_SECRET_KEY` in the local `.env` to the generated value. Leave the PostgreSQL fields empty for a fresh SQLite database. For PostgreSQL, create the database first and set all five fields.

```powershell
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py setup_roles
.\.venv\Scripts\python manage.py createsuperuser
.\.venv\Scripts\python manage.py test
.\.venv\Scripts\python manage.py runserver
```

Open [Django administration](http://127.0.0.1:8000/users/admin/) and create a separate test user. Assign that user to the **Employee** group. The application login requires a group even for staff accounts. Other supported groups are **Manager** and **Administrator**. For styled Django admin pages, set `DJANGO_DEBUG=true` only on a local development machine.

### React interface

In another terminal at the repository root, run the following commands.

```powershell
cd frontend
Copy-Item .env.example .env.local
npm ci
npm start
```

Open [localhost:3000](http://localhost:3000) and sign in with the employee account. Try a short synthetic PDF. The first upload downloads model weights from Hugging Face and may take several minutes. Text beyond the models' context windows is truncated. Run `npm run build` to verify the frontend.

## Local API and optional features

| Path | Purpose |
| --- | --- |
| `/users/api/login/` | Username and password to JWT pair and dashboard role |
| `/documents/documents/` | List or upload documents using multipart fields `title`, `file_path` and `status` |
| `/documents/workflow-instances/` | Review assigned workflow instances |
| `/api/users/` | Staff and administrator directory |

- **Nextcloud** stays off until all three corresponding variables are set. Use the WebDAV base URL ending in `/remote.php/dav/files` and a dedicated test account with an app password.
- **GraphQL** is disabled by default. Set `ENABLE_GRAPHQL=true` to expose the staff-only route at `/graphql/`.
- **SOAP and manager assignment** are experimental. Install `requirements-optional.txt` separately for these integrations. Keep SOAP off outside an isolated test environment. It requires Nextcloud credentials, a dedicated local user matching `REST_API_USERNAME` and separate REST bridge credentials.
- **Reinforcement learning** is off by default. Uploads do not automatically assign managers in this mode. The experimental training command is `python manage.py train_rl` from the activated backend environment. It requires manager accounts and workflow data. The current lookup expects `Report`, `invoice` and `Contract` with that capitalization. Only enable `USE_RL` after training and validating a trusted local model.

## Testing and privacy

The tests cover role-based login, employee document isolation, directory restrictions and upload processing with mocked NLP models. No documents, databases, trained checkpoints or credentials are distributed. Use synthetic data for development. Review object permissions, file validation, storage and external integrations before handling real records.
