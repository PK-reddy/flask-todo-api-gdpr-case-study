# Flask ToDo API and GDPR Case Study

This project pairs a working task-management API with a design question: how much information does a personalization provider need to suggest what a user should do next? A task title can reveal details about work, study, or health. The accompanying case study explores when an overdue count or a due date could serve the same purpose as sharing the full task text.

Developed for the IS41090 final project in the MSc Information Systems programme at University College Dublin.

## Implemented features

- Create, read, update, and delete tasks through a Flask JSON API.
- Store a required title, optional description and due date, completion status, and creation and update timestamps in SQLite.
- Search tasks by title, filter active or completed tasks, and toggle completion through the browser routes documented in the working-model PDF.
- Validate task titles and due dates, and return a `404` response when an API request refers to an unknown task ID.

The supplied Python files support the JSON API independently. The browser routes also require four Jinja templates under `templates/todos/`: `index.html`, `new.html`, `detail.html`, and `edit.html`. The working-model PDF shows those screens. The template files were not included in the project attachments.

## Run the API locally

From the directory containing `app.py` and `model.py`, use Python 3.10 or later. On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install Flask Flask-SQLAlchemy Flask-Migrate
python -c "from app import app, db; ctx = app.app_context(); ctx.push(); db.create_all(); ctx.pop()"
python -m flask --app app run
```

The database is stored at `instance/app.db`. Open `http://127.0.0.1:5000/api/todos` to view the task list. A newly initialized database returns `[]`.

## API endpoints

| Method | Endpoint | Behaviour |
| --- | --- | --- |
| `GET` | `/api/todos` | List all tasks, newest first |
| `POST` | `/api/todos` | Create a task and return the new record with status `201` |
| `GET` | `/api/todos/<id>` | Retrieve one task |
| `PUT` or `PATCH` | `/api/todos/<id>` | Update the supplied fields and preserve omitted fields |
| `DELETE` | `/api/todos/<id>` | Delete a task and return `{"deleted": true}` |

### Example

Create a task with a due date:

```bash
curl -X POST http://127.0.0.1:5000/api/todos \
  -H 'Content-Type: application/json' \
  -d '{"title":"Review the privacy report","due_date":"2026-12-15"}'
```

Use the `id` returned by that request to mark the task complete. For example, if the ID is `1`:

```bash
curl -X PATCH http://127.0.0.1:5000/api/todos/1 \
  -H 'Content-Type: application/json' \
  -d '{"is_completed":true}'
```

## GDPR and proposed personalization services

The companion report examines a hypothetical partnership with a personalization provider. Its proposals include a ranked “due today” list, aggregate productivity metrics, task-change notifications, user preferences and consent controls, and JSON or CSV export.

One design choice is to calculate overdue counts inside the app and share only the aggregate needed for a reminder. The current API serves a single shared task list. Authentication, per-user access controls, and the proposed provider services are outside the supplied implementation.

## Project files

| File | Contents |
| --- | --- |
| `app.py` | Flask application, database configuration, browser routes, validation, and JSON endpoints |
| `model.py` | SQLAlchemy `Todo` model and JSON serialization |
| `ToDo_working_model_25209399.pdf` | Illustrated walkthrough of creating, editing, filtering, completing, and deleting tasks |
| `25209399_GDPR_TodoApp.pdf` | Analysis of personalization services, data sharing, and GDPR considerations |

## Author

Pavan Kalyan Reddy Vallabureddy  
MSc Information Systems, University College Dublin
