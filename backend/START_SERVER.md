# Backend Server - Quick Start Guide

## ✓ Status: All Issues Fixed!

### Issues Resolved:
1. ✓ Database migrations completed (Phase V columns added)
2. ✓ Database constraints fixed (uppercase/lowercase enum values)
3. ✓ Authentication endpoints working
4. ✓ Task CRUD operations working
5. ✓ Search, filtering, and sorting working

## Start Server

```bash
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

## Quick Test

```bash
# Health check
curl http://127.0.0.1:8000/health

# Signin (use your credentials)
curl -X POST http://127.0.0.1:8000/api/signin \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"testpass123"}'

# Create a task (replace YOUR_TOKEN with token from signin)
curl -X POST http://127.0.0.1:8000/api/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"title":"Test Task","description":"Testing","priority":"high","tags":["test"]}'

# Get all tasks
curl -X GET http://127.0.0.1:8000/api/ \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Available Endpoints

### Authentication
- `POST /api/signup` - Create account
- `POST /api/signin` - Login
- `GET /api/me` - Get current user

### Tasks
- `POST /api/` - Create task
- `GET /api/` - Get all tasks (with filters)
- `GET /api/{id}` - Get specific task
- `PUT /api/{id}` - Update task
- `PATCH /api/{id}/complete` - Toggle completion
- `DELETE /api/{id}` - Delete task

### Query Parameters for GET /api/
- `search` - Search in title/description
- `status` - Filter by status (todo, in-progress, completed)
- `priority` - Filter by priority (low, medium, high, urgent)
- `tags` - Filter by tags
- `sort_by` - Sort field (created_at, title, priority, due_date)
- `sort_order` - Sort direction (asc, desc)
- `limit` - Results per page (default: 100)
- `offset` - Skip results (default: 0)

## Test User Credentials
- Email: test@example.com
- Password: testpass123

## Server URL
http://127.0.0.1:8000

## API Documentation
Visit http://127.0.0.1:8000/docs for interactive API documentation (Swagger UI)
