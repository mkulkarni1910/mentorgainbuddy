# AI Mentor Buddy

An intelligent chatbot assistant for mentor-mentee platforms, providing contextual guidance and support to mentors, mentees, and administrators.

## Overview

AI Mentor Buddy is a production-ready application that integrates with mentor-mentee platforms to provide:

- **Context-aware AI assistance** for mentors, mentees, and administrators
- **Document-based knowledge retrieval** from organizational resources
- **Role-based access control** with different capabilities for each user type
- **Conversation management** with feedback and usage controls
- **Administrative controls** for platform configuration and governance

## Architecture

```
ai-mentor-buddy/
├── backend/          # FastAPI backend service
├── frontend/         # React frontend application
├── docs/             # Documentation and API specs
├── tests/            # Test suites
├── scripts/          # Deployment and utility scripts
├── config/           # Configuration files
└── docker-compose.yml # Local development setup
```

## User Roles

### Mentor
- Provides guidance and mentorship
- Accesses AI assistance for mentoring strategies
- Manages mentee relationships and goals

### Mentee
- Seeks mentoring and career guidance
- Interacts with AI for learning support
- Tracks personal development goals

### Admin
- Manages platform configuration
- Uploads organizational documents
- Controls access and feature toggles
- Monitors usage and feedback

## Key Features

- **Intelligent Document Retrieval**: AI accesses organizational documents (HR policies, training materials, etc.)
- **Conversation Management**: Full chat history with context awareness
- **Mentor Discovery**: AI-powered mentor recommendations
- **Feedback System**: Thumbs up/down for continuous improvement
- **Usage Controls**: Daily conversation limits and guardrails
- **Role-based Access**: Different features for different user types

## Getting Started

### Prerequisites
- Node.js 18+
- Python 3.11+
- PostgreSQL 14+
- Redis 7+

### Quick Start
```bash
# Clone and setup
git clone <repository-url>
cd ai-mentor-buddy

# Start development environment
docker-compose up -d

# Install dependencies
cd backend && pip install -r requirements.txt
cd ../frontend && npm install

# Run development servers
npm run dev  # Frontend on :3000
cd ../backend && uvicorn main:app --reload  # Backend on :8000
```

## Documentation

- [API Documentation](./docs/api.md)
- [Deployment Guide](./docs/deployment.md)
- [Development Setup](./docs/development.md)
- [Architecture Overview](./docs/architecture.md)

## License

MIT License - see LICENSE file for details.
