# MentorGain 🚀

An AI-powered mentoring platform that transforms professional development through intelligent matching, contextual guidance, and seamless mentor-mentee collaboration.

![MentorGain](https://img.shields.io/badge/AI-Powered-blue) ![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4-green) ![FastAPI](https://img.shields.io/badge/FastAPI-Backend-red) ![React](https://img.shields.io/badge/React-Frontend-cyan)

## 🌟 Overview

MentorGain is a next-generation mentoring platform powered by OpenAI that revolutionizes professional development through:

- **🤖 AI-Powered Guidance**: Contextual, intelligent responses tailored to each user's role and goals
- **🎯 Smart Mentor Matching**: AI-driven recommendations based on expertise and compatibility
- **📁 Intelligent Knowledge Base**: RAG-powered document search and organizational learning
- **📊 Real-time Analytics**: Live insights into mentoring effectiveness and engagement
- **🚀 Seamless Integration**: Embeddable widget for existing platforms

## 🚀 Live Demo

Experience MentorGain in action:

```bash
# Run the AI-powered demo
python3 ai_powered_demo.py
# Visit: http://localhost:8003/demo
```

**Demo Features:**
- Real OpenAI integration with contextual responses
- Database-driven user profiles and mentor matching
- Beautiful Markdown formatting with follow-up questions
- Role-based interactions (Mentee, Mentor, Admin)

## 🏗️ Tech Stack

**Backend:**
- **FastAPI** - High-performance Python web framework
- **PostgreSQL** - Primary database with JSONB support
- **Redis** - Caching and session management
- **OpenAI GPT-4** - AI-powered responses and reasoning
- **MinIO** - Document storage and management

**Frontend:**
- **React + TypeScript** - Modern web interface
- **Material-UI** - Professional component library
- **Zustand** - Lightweight state management

**Infrastructure:**
- **Docker** - Containerization and deployment
- **Alembic** - Database migrations
- **AsyncPG** - High-performance database connector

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
