# CS348_Internet_Archive_Wayback_Machine_View

A simpler way to navigate archived AO3 works from the Wayback Machine.

## Stack
- Backend: Python, Flask
- ORM: SQLAlchemy (Flask-SQLAlchemy)
- Database: SQLite
- Frontend: HTML, JavaScript

## Database Design
- `authors`: `author_id` (PK), `name` (unique)
- `tags`: `tag_id` (PK), `name` (unique)
- `works`: `work_id` (PK), `author_id` (FK -> authors), `title`, `status`,
  `kudos`, `summary`, `ao3_work_id`, `wayback_url`, `edit_date`
- `work_tags`: (`work_id` FK, `tag_id` FK), composite PK. Junction table for the
  many-to-many relationship between works and tags.

## Features
- Insert, update, and delete works (and their tags)
- Filter works by status, author, tag, kudos range, and last-edited date range
- Dynamic drop-downs and checkboxes populated from the database
- SQL injection protection via SQLAlchemy bound parameters and input validation
- Indexes on the columns used by the report filters
- Explicit transaction handling with rollback on failure

## How to Run Locally
```bash
pip install -r requirements.txt
python project.py
```

Then open http://127.0.0.1:5000 in your browser.

## Demo
Link for GCP version in pdf submitted in BrightSpace.
## AI Usage
Claude for initial project setup, debugging and ui help.
