# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Development Commands

### Environment Setup
```bash
# Setup development environment with Docker
npm run docker:up           # Start all services (PostgreSQL, Redis, MinIO)
npm run docker:down         # Stop all services
npm run docker:build        # Build all Docker containers

# Install dependencies
cd backend && pip install -r requirements.txt
cd frontend && npm install
```

### Development Servers
```bash
# Start both frontend and backend together
npm run dev

# Start services individually
npm run dev:frontend        # Frontend dev server on :3000
npm run dev:backend         # FastAPI backend on :8000

# Backend only (from backend directory)
cd backend && uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Testing
```bash
# Run all tests
npm run test

# Run tests individually
npm run test:frontend       # React/TypeScript tests
npm run test:backend        # pytest backend tests

# Backend testing (from backend directory)
cd backend && pytest                    # All tests
cd backend && pytest tests/test_api/    # Specific test directory
cd backend && pytest -v tests/test_models/test_user.py  # Single test file
```

### Code Quality
```bash
# Lint all code
npm run lint

# Fix linting issues
npm run lint:frontend -- --fix
cd backend && black . && isort .

# Format code
npm run format

# Backend formatting/linting (from backend directory)
cd backend && black .       # Format Python code
cd backend && isort .       # Sort Python imports
cd backend && flake8 .      # Check code style
cd backend && mypy .        # Type checking
```

### Database Operations
```bash
# Run database migrations (from backend directory)
cd backend && alembic upgrade head

# Create new migration
cd backend && alembic revision --autogenerate -m "Description"

# Reset database
cd backend && alembic downgrade base && alembic upgrade head
```

## Architecture Overview

### Tech Stack
- **Backend**: FastAPI (Python) with PostgreSQL, Redis, MinIO
- **Frontend**: React + TypeScript + Material-UI
- **AI**: OpenAI, Anthropic, Cohere with vector embeddings (Pinecone/ChromaDB)
- **Authentication**: JWT tokens
- **Storage**: MinIO for document storage, Redis for caching

### Project Structure
```
ai-mentor-buddy/
├── backend/          # FastAPI backend
│   ├── core/         # Configuration, database, logging
│   ├── models/       # Database models
│   ├── api/          # REST API endpoints (/api/v1/*)
│   ├── services/     # Business logic (AI, embeddings, storage)
│   └── schemas/      # Pydantic models
├── frontend/         # React TypeScript frontend
│   └── src/
│       ├── components/  # UI components (Widget, Chat, etc.)
│       ├── store/       # Zustand state management
│       └── types/       # TypeScript type definitions
└── docs/            # API documentation and guides
```

### Key Architectural Patterns

**CTA Widget Integration**: The core feature is an embeddable chat widget (`AIMentorBuddyWidget.tsx`) designed to be integrated into existing mentor-mentee platforms. It provides:
- Floating chat interface with customizable themes
- Quick actions for common user intents
- Session management and context preservation

**AI Service Architecture**: Multi-provider AI system with fallbacks:
- Primary/fallback AI providers (OpenAI → Anthropic → Cohere)
- Document-based RAG (Retrieval Augmented Generation) using vector embeddings
- Mentor recommendation system based on user context and expertise matching

**Role-Based Context**: Three distinct user roles with different capabilities:
- **Mentee**: Career guidance, mentor discovery, learning support
- **Mentor**: Mentoring strategies, mentee management, guidance resources  
- **Admin**: Platform configuration, document management, analytics

**Document Processing Pipeline**: 
- File upload → Text extraction → Embedding generation → Vector storage → Semantic search
- Supports PDF, DOCX, TXT with configurable access controls per organization

### Environment Configuration

The application uses extensive configuration through environment variables (see `.env.example`). Key configurations:
- **AI Providers**: Configure primary/fallback AI services with API keys
- **Vector Database**: Pinecone for production, ChromaDB for local development
- **Rate Limiting**: Configurable daily conversation limits and per-minute rate limits
- **Feature Flags**: Enable/disable mentor recommendations, document search, analytics

### Database Models

Core entities:
- **User**: External user ID mapping with role and organization context
- **Conversation**: Chat sessions with context type and metadata
- **Message**: Individual chat messages with AI responses and feedback
- **Document**: Uploaded files with embeddings for semantic search
- **UserProfile**: Mentor/mentee profiles with skills and preferences

### API Structure

RESTful API with these main groups:
- `/api/v1/auth/*` - JWT-based authentication
- `/api/v1/chat/*` - Conversation and messaging
- `/api/v1/documents/*` - Document upload and search
- `/api/v1/users/*` - User profiles and mentor recommendations
- `/api/v1/feedback/*` - Rating and feedback collection
- `/api/v1/admin/*` - Organization management
- `/api/v1/cta/*` - Widget configuration and session initialization

## Development Guidelines

### Adding New AI Providers
When adding new AI providers, update:
1. `backend/services/ai_service.py` - Add provider client initialization
2. `backend/core/config.py` - Add provider-specific configuration
3. Update the fallback chain in `generate_response()` method

### Widget Customization
The CTA widget supports extensive theming through `WidgetConfig`:
- Theme colors, typography, positioning
- Feature toggles (mentor recommendations, document search)
- Custom quick actions based on user role and context

### Document Processing
New document types require updates to:
1. `backend/services/text_extraction.py` - Add extraction logic
2. `backend/core/config.py` - Update `ALLOWED_DOCUMENT_TYPES`
3. Frontend upload component validation

### Rate Limiting
Rate limits are applied at multiple levels:
- Global API rate limiting via `slowapi`
- User-specific conversation limits
- Per-endpoint rate limiting for sensitive operations

### Testing Strategy
- **Backend**: pytest with asyncio for API endpoints, database operations, and AI service integration
- **Frontend**: React Testing Library for component testing
- **Integration**: Test CTA widget integration with mock mentor-mentee platform data

### Deployment Considerations
- Environment-specific configuration validation (see `validate_settings()`)
- Health check endpoints for load balancers (`/health`)
- Structured logging with request tracing
- Database migration handling via Alembic
- Vector database index management for document search performance

### Security Notes
- JWT tokens with configurable expiration
- CORS configuration for frontend integration
- Rate limiting to prevent abuse  
- Content filtering for inappropriate messages
- Role-based access control for documents and features
