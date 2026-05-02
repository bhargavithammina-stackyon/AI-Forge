## 🚀 Stackyon Mail - Setup & Run Instructions

### Project Overview
Stackyon Mail is an AI-powered email assistant built with:
- **Backend**: FastAPI (Python) with custom JWT authentication
- **Frontend**: React 18 + TypeScript + Tailwind CSS
- **Database**: PostgreSQL with SQLAlchemy async ORM
- **AI**: LangChain with Gemini (via LiteLLM or direct API)
- **Authentication**: Custom JWT tokens with bcrypt password hashing

---

## 📋 Prerequisites

1. **Python 3.13+** - For backend
2. **Node.js 18+** - For frontend
3. **PostgreSQL** - Database (Supabase recommended)
4. **Git** - Version control

---

## 🛠️ Backend Setup

### 1. Install Dependencies

```bash
cd backend
python -m pip install -r requirements.txt
```

**Key dependencies:**
- `fastapi` - Web framework
- `sqlalchemy` + `asyncpg` - Database ORM and async driver
- `bcrypt` - Password hashing
- `PyJWT` - JWT token management
- `langchain` + `langchain-google-genai` - AI integration
- `pydantic-settings` - Configuration management

### 2. Create Database Tables

Run the migration script in your PostgreSQL/Supabase SQL editor:

```sql
-- backend/migrations_auth.sql
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(36) PRIMARY KEY,
    full_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_email ON users(email);
```

### 3. Configure Environment Variables

Update `backend/.env`:

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:password@host:5432/database

# JWT Configuration
JWT_SECRET_KEY=your-super-secret-key-change-in-production-min-32-chars
JWT_ALGORITHM=HS256

# LiteLLM (for Gemini via proxy)
LITELLM_PROXY_URL=https://litellm.yourcompany.com
LITELLM_VIRTUAL_KEY=sk-xxxxx
LITELLM_MODEL=gemini/gemini-2.5-flash

# CORS
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

### 4. Run Backend Server

```bash
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend will be available at: `http://127.0.0.1:8000`
- API Docs: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/health`

---

## 🎨 Frontend Setup

### 1. Install Dependencies

```bash
cd frontend
npm install
```

### 2. Configure Environment Variables

Update or create `frontend/.env`:

```env
VITE_SUPABASE_URL=https://project-ref.supabase.co
VITE_SUPABASE_ANON_KEY=eyJhbGc...
VITE_API_BASE=http://127.0.0.1:8000
```

### 3. Run Development Server

```bash
cd frontend
npm run dev
```

Frontend will be available at: `http://127.0.0.1:5173`

### 4. Build for Production

```bash
npm run build
```

Output: `frontend/dist/`

---

## 🔐 Authentication Flow

### Signup
```
POST /api/auth/signup
Content-Type: application/json

{
  "full_name": "John Doe",
  "email": "john@gmail.com",
  "password": "Secure@Pass123",
  "confirm_password": "Secure@Pass123"
}

Response:
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer",
  "user": {
    "id": "uuid",
    "full_name": "John Doe",
    "email": "john@gmail.com"
  }
}
```

### Login
```
POST /api/auth/login
Content-Type: application/json

{
  "email": "john@gmail.com",
  "password": "Secure@Pass123"
}

Response:
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer",
  "user": { ... }
}
```

### Token Usage
```
GET /api/threads
Authorization: Bearer eyJhbGc...
```

---

## ✅ Email Validation

- **Only Gmail addresses accepted**: `name@gmail.com`
- Format validation with regex: `/^[a-zA-Z0-9._%+-]+@gmail\.com$/`
- Domain checking on both frontend and backend

---

## 🔒 Password Requirements

Passwords must contain:
- ✅ Minimum 8 characters
- ✅ At least one uppercase letter (A-Z)
- ✅ At least one lowercase letter (a-z)
- ✅ At least one digit (0-9)
- ✅ At least one special character (!@#$%^&*)

Example: `SecurePass123!`

---

## 📁 Project Structure

```
AI_Forge/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── auth.py          # Signup/Login endpoints
│   │   │   └── chat.py          # Chat endpoints
│   │   ├── core/
│   │   │   ├── config.py        # Settings/env vars
│   │   │   ├── jwt.py           # JWT token functions
│   │   │   └── security.py      # Auth dependencies
│   │   ├── db/
│   │   │   ├── base.py          # SQLAlchemy Base
│   │   │   ├── session.py       # DB connection
│   │   │   ├── auth_repository.py # User queries
│   │   │   └── chat_repository.py # Chat queries
│   │   ├── models/
│   │   │   └── user.py          # User model
│   │   ├── schemas/
│   │   │   ├── auth_new.py      # Auth request/response
│   │   │   └── thread.py        # Chat schemas
│   │   ├── services/
│   │   │   ├── new_auth_service.py # Auth logic
│   │   │   └── chat_service.py     # Chat logic
│   │   ├── ai/
│   │   │   ├── llm.py           # LLM factory
│   │   │   └── chains/
│   │   │       └── chat_chain.py # LCEL chain
│   │   └── main.py              # FastAPI app
│   ├── requirements.txt          # Dependencies
│   ├── .env                      # Configuration
│   └── migrations_auth.sql       # Database schema
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── auth/
│   │   │   │   └── Login.tsx     # Login/Signup form
│   │   │   └── chat/
│   │   │       ├── InputBar.tsx
│   │   │       ├── MessageList.tsx
│   │   │       └── ThreadSidebar.tsx
│   │   ├── hooks/
│   │   │   └── useChat.ts        # Chat state hook
│   │   ├── lib/
│   │   │   ├── auth.ts           # JWT auth functions
│   │   │   ├── apiClient.ts      # API calls
│   │   │   └── supabase.ts       # Supabase client
│   │   ├── types/
│   │   │   └── chat.ts           # TypeScript types
│   │   ├── pages/
│   │   │   └── ChatPage.tsx      # Main chat page
│   │   └── App.tsx               # Root component
│   ├── package.json              # Dependencies
│   ├── .env                      # Configuration
│   ├── tailwind.config.cjs       # Tailwind config
│   └── vite.config.ts            # Vite config
```

---

## 🧪 Testing the System

### 1. Health Check
```bash
curl http://127.0.0.1:8000/health
# Response: {"status": "ok"}
```

### 2. Signup Test
```bash
curl -X POST http://127.0.0.1:8000/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "full_name": "Test User",
    "email": "test@gmail.com",
    "password": "TestPass123!",
    "confirm_password": "TestPass123!"
  }'
```

### 3. Login Test
```bash
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@gmail.com",
    "password": "TestPass123!"
  }'
```

### 4. Frontend Test
1. Open `http://127.0.0.1:5173` in browser
2. Sign up with Gmail account
3. Create a new chat
4. Send a message
5. Verify response from AI

---

## 🚨 Common Issues

### Issue: "Invalid email" error
**Solution**: Use a valid Gmail address (e.g., `name@gmail.com`)

### Issue: "Weak password" error
**Solution**: Use at least 8 chars with uppercase, lowercase, number, and special char

### Issue: Database connection error
**Solution**: 
- Verify DATABASE_URL in .env
- Ensure PostgreSQL server is running
- Run migration SQL script

### Issue: CORS error in frontend
**Solution**: 
- Check CORS_ORIGINS in backend/.env
- Frontend URL should be included (e.g., `http://127.0.0.1:5173`)

### Issue: JWT token expired
**Solution**: Token expires after 7 days. User needs to log in again.

---

## 📚 API Reference

### Authentication Endpoints

#### POST /api/auth/signup
Create a new user account

#### POST /api/auth/login
Authenticate user and get JWT token

#### GET /api/auth/me
Get current user (protected)

### Chat Endpoints

#### GET /api/threads
List all threads for user (protected)

#### POST /api/threads
Create new chat thread (protected)

#### GET /api/threads/{thread_id}/messages
Get messages in thread (protected)

#### POST /api/threads/{thread_id}/messages
Send message to thread (protected)

---

## 🔄 Deployment Checklist

- [ ] Run database migrations
- [ ] Update JWT_SECRET_KEY (use secure random key)
- [ ] Set CORS_ORIGINS to production domain
- [ ] Update DATABASE_URL to production DB
- [ ] Set LiteLLM credentials or Gemini API key
- [ ] Build frontend: `npm run build`
- [ ] Deploy `frontend/dist/` to static hosting
- [ ] Deploy backend with `gunicorn` or similar
- [ ] Set up SSL/TLS certificates
- [ ] Configure environment variables on production server

---

## 📞 Support

For issues or questions:
1. Check the troubleshooting section above
2. Review API documentation at `http://127.0.0.1:8000/docs`
3. Check browser console for frontend errors
4. Check server logs for backend errors

---

## 📝 License

Stackyon Mail © 2026. All rights reserved.
