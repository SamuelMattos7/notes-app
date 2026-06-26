# Notes App

An AI-powered notes application with a FastAPI backend and a React frontend, designed to run serverlessly on AWS. It supports secure file uploads to S3, JWT-based authentication, tagging, and pinned notes — with an AI chatbot for note and document analysis currently in development.

## Features

- **User accounts** — registration, login (JWT access tokens), password reset via email, profile pictures stored on S3
- **Notes** — create, update, delete, and pin notes
- **Tags** — organize notes with user-scoped tags
- **File attachments** — upload files to notes, securely stored in S3 with presigned download URLs
- **Pagination** — paginated note listings
- **🚧 AI Chatbot (in progress)** — a RAG-based chatbot that will let users ask questions, get summaries, and chat directly with their notes and uploaded documents

## Tech Stack

**Backend**
- [FastAPI](https://fastapi.tiangolo.com/) (Python 3.12)
- [SQLAlchemy](https://www.sqlalchemy.org/) (async) + [Alembic](https://alembic.sqlalchemy.org/) migrations
- PostgreSQL (via `asyncpg`)
- JWT authentication (`PyJWT`) + `pwdlib`/argon2 password hashing
- AWS S3 for file storage (`boto3`)
- Email sending for password resets (`aiosmtplib`, Jinja2 templates)
- Packaged for AWS Lambda via [Mangum](https://github.com/jordaneremieff/mangum) and deployed with Docker

**Frontend**
- [React 18](https://react.dev/) + [Vite](https://vitejs.dev/)
- React Router
- Axios for API calls
- Served via Nginx in production (Dockerized)

## Project Structure

```
notes-app/
├── app/                        # FastAPI backend
│   ├── main.py                 # App entrypoint, routers, CORS, Lambda handler
│   ├── auth.py                 # JWT auth, password hashing, current-user dependency
│   ├── config.py                # Environment-based settings (pydantic-settings)
│   ├── db/                     # Database engine/session setup
│   ├── models/                 # SQLAlchemy models (User, Notes, Tag, NoteFile, etc.)
│   ├── routers/                 # API routes: notes, users, tags
│   ├── schemas/                 # Pydantic request/response schemas
│   ├── services/                # File handling, email, image utilities
│   └── templates/               # Email templates (e.g. password reset)
├── notesapp-frontend/           # React + Vite frontend
│   └── src/
│       ├── api/                 # Axios API client
│       ├── components/          # Shared UI components
│       ├── context/              # Auth context
│       └── pages/               # Login, Register, Dashboard, Note Editor, etc.
├── Dockerfile                   # Backend container (AWS Lambda base image)
├── alembic.ini                  # Migration config
└── requirements.txt              # Backend dependencies
```

## Getting Started

### Backend

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Create a `.env` file in the project root with at least:
   ```env
   SECRET_KEY=your-secret-key
   DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/notesapp
   S3_BUCKET_NAME=your-bucket-name
   S3_REGION=us-east-2
   S3_ACCESS_KEY_ID=your-access-key
   S3_SECRET_ACCESS_KEY=your-secret-key
   FRONTEND_URL=http://localhost:5173
   ```
3. Run database migrations:
   ```bash
   alembic upgrade head
   ```
4. Start the API server:
   ```bash
   uvicorn app.main:app --reload
   ```

### Frontend

```bash
cd notesapp-frontend
npm install
npm run dev
```

### Docker (Backend)

The backend is built on the AWS Lambda Python base image and exposed through Mangum, making it deployable directly as a Lambda function behind API Gateway:

```bash
docker build -t notes-app-backend .
```

## Roadmap

- [ ] **AI chatbot for note and document analysis** (in progress) — RAG-based assistant to answer questions, summarize content, and chat with stored notes and uploaded files
- [ ] Additional note search/filter capabilities
- [ ] Expanded test coverage

## License

No license specified yet.
