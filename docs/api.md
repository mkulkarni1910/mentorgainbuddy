# AI Mentor Buddy API Documentation

## Overview

The AI Mentor Buddy API provides endpoints for integrating AI-powered mentoring assistance into mentor-mentee platforms. The API handles user authentication, conversation management, document processing, and AI-powered responses.

**Base URL**: `https://api.your-domain.com/api/v1`

## Authentication

All API requests require authentication using JWT tokens.

### Obtain Access Token

```http
POST /auth/login
Content-Type: application/json

{
  "external_user_id": "user123",
  "organization_id": "org456",
  "user_data": {
    "name": "John Doe",
    "email": "john@example.com",
    "role": "mentee"
  }
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "refresh_token": "refresh_token_here"
}
```

## Widget Integration

### Get Widget Configuration

Retrieve configuration settings for the CTA widget.

```http
GET /cta/widget-config
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "widget_id": "ai-mentor-buddy",
  "title": "AI Mentor Assistant",
  "subtitle": "Get instant help with mentoring questions",
  "theme": {
    "primary_color": "#2563eb",
    "secondary_color": "#64748b",
    "border_radius": "8px",
    "font_family": "Inter, system-ui, sans-serif"
  },
  "position": {
    "bottom": "20px",
    "right": "20px",
    "width": "60px",
    "height": "60px",
    "expanded_width": "400px",
    "expanded_height": "600px"
  },
  "features": {
    "mentor_recommendations": true,
    "document_search": true,
    "goal_tracking": true,
    "quick_responses": true
  }
}
```

### Initialize Session

Initialize a new session for a user interacting with the CTA.

```http
POST /cta/initialize-session
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "user_context": {
    "current_page": "/dashboard",
    "recent_activity": ["viewed_profile", "searched_mentors"]
  }
}
```

**Response:**
```json
{
  "session_id": "sess_12345",
  "welcome_message": "Hi John! I'm your AI mentor assistant. How can I help you today?",
  "quick_actions": [
    {
      "id": "find_mentor",
      "label": "Find a mentor",
      "category": "mentee"
    },
    {
      "id": "career_advice",
      "label": "Career guidance",
      "category": "general"
    }
  ]
}
```

## Chat & Conversations

### Start Conversation

```http
POST /chat/conversations
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "context_type": "general",
  "context_metadata": {
    "source": "widget_cta",
    "user_intent": "career_guidance"
  }
}
```

**Response:**
```json
{
  "conversation_id": "conv_12345",
  "status": "active",
  "created_at": "2024-01-15T10:30:00Z"
}
```

### Send Message

```http
POST /chat/message
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "conversation_id": "conv_12345",
  "message": "I'm looking for guidance on career development in software engineering",
  "message_type": "user"
}
```

**Response:**
```json
{
  "message_id": "msg_67890",
  "ai_response": {
    "content": "I'd be happy to help you with career development in software engineering! Based on your profile and industry trends, here are some key areas to focus on...",
    "referenced_documents": ["doc_123", "doc_456"],
    "referenced_profiles": ["mentor_789"],
    "confidence_score": 0.92,
    "suggested_actions": [
      {
        "type": "mentor_recommendation",
        "data": {
          "mentor_id": "mentor_789",
          "match_score": 0.85
        }
      }
    ]
  },
  "timestamp": "2024-01-15T10:31:00Z"
}
```

### Get Conversation History

```http
GET /chat/conversations/{conversation_id}/messages
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "conversation_id": "conv_12345",
  "messages": [
    {
      "id": "msg_1",
      "content": "Hello! How can I help you today?",
      "type": "ai",
      "timestamp": "2024-01-15T10:30:00Z"
    },
    {
      "id": "msg_2",
      "content": "I need career advice",
      "type": "user",
      "timestamp": "2024-01-15T10:30:30Z",
      "feedback": {
        "type": "thumbs_up",
        "timestamp": "2024-01-15T10:31:00Z"
      }
    }
  ],
  "total_messages": 15,
  "has_more": false
}
```

## User Management

### Get User Profile

```http
GET /users/profile
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "user_id": "user_12345",
  "external_user_id": "platform_user_123",
  "organization_id": "org_456",
  "name": "John Doe",
  "email": "john@example.com",
  "role": "mentee",
  "department": "Engineering",
  "designation": "Software Developer",
  "preferences": {
    "ai_personality": "professional",
    "topics_of_interest": ["career_development", "technical_skills"],
    "mentoring_focus": ["leadership", "technical_growth"]
  },
  "usage_stats": {
    "total_conversations": 25,
    "daily_conversation_count": 3,
    "last_interaction": "2024-01-15T10:30:00Z"
  }
}
```

### Update User Preferences

```http
PUT /users/profile/preferences
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "ai_personality": "friendly",
  "topics_of_interest": ["leadership", "career_development"],
  "notification_frequency": "moderate"
}
```

### Get Mentor Recommendations

```http
GET /users/mentors/recommendations
Authorization: Bearer <access_token>
Query Parameters:
  - limit: 5
  - expertise: "software_engineering"
  - department: "engineering"
```

**Response:**
```json
{
  "recommendations": [
    {
      "mentor_id": "mentor_789",
      "name": "Sarah Smith",
      "department": "Engineering",
      "designation": "Senior Software Architect",
      "expertise": ["software_architecture", "leadership", "career_growth"],
      "bio": "10+ years of experience in software development and team leadership",
      "match_score": 0.92,
      "availability": "available",
      "reasons": [
        "Similar technical background",
        "Strong leadership experience",
        "Excellent mentoring track record"
      ]
    }
  ],
  "total_matches": 12
}
```

## Document Management

### Upload Document

```http
POST /documents/upload
Authorization: Bearer <access_token>
Content-Type: multipart/form-data

file: <file_data>
title: "HR Policy Manual"
document_type: "hr_policy"
description: "Updated HR policies for 2024"
tags: ["hr", "policies", "2024"]
is_public: true
```

**Response:**
```json
{
  "document_id": "doc_12345",
  "title": "HR Policy Manual",
  "file_path": "documents/org_456/hr_policy_manual.pdf",
  "status": "uploaded",
  "embedding_status": "pending",
  "upload_date": "2024-01-15T10:30:00Z"
}
```

### Search Documents

```http
GET /documents/search
Authorization: Bearer <access_token>
Query Parameters:
  - q: "vacation policy"
  - document_type: "hr_policy"
  - limit: 10
```

**Response:**
```json
{
  "results": [
    {
      "document_id": "doc_123",
      "title": "Employee Handbook - Vacation Policy",
      "document_type": "hr_policy",
      "relevance_score": 0.95,
      "excerpt": "Vacation time accrues based on years of service...",
      "tags": ["hr", "vacation", "policies"]
    }
  ],
  "total_results": 3,
  "query_time_ms": 45
}
```

## Feedback

### Submit Feedback

```http
POST /feedback
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "message_id": "msg_12345",
  "feedback_type": "thumbs_up",
  "comment": "Very helpful response",
  "context_helpful": true,
  "accuracy_rating": 5
}
```

**Response:**
```json
{
  "feedback_id": "feedback_67890",
  "status": "recorded",
  "timestamp": "2024-01-15T10:35:00Z"
}
```

### Get Analytics

```http
GET /feedback/analytics
Authorization: Bearer <access_token>
Query Parameters:
  - start_date: "2024-01-01"
  - end_date: "2024-01-31"
  - metric: "satisfaction"
```

**Response:**
```json
{
  "period": {
    "start_date": "2024-01-01",
    "end_date": "2024-01-31"
  },
  "metrics": {
    "total_interactions": 1250,
    "satisfaction_rate": 0.87,
    "thumbs_up": 1088,
    "thumbs_down": 162,
    "average_rating": 4.2,
    "response_accuracy": 0.89
  },
  "trends": {
    "daily_interactions": [45, 52, 38, 67, 43],
    "satisfaction_trend": [0.85, 0.87, 0.89, 0.86, 0.87]
  }
}
```

## Admin Panel

### Get Dashboard Stats

```http
GET /admin/dashboard
Authorization: Bearer <admin_access_token>
```

**Response:**
```json
{
  "organization_stats": {
    "total_users": 456,
    "active_users_today": 123,
    "total_conversations": 5670,
    "total_documents": 89,
    "satisfaction_rate": 0.87
  },
  "usage_stats": {
    "daily_conversations": [45, 52, 38, 67, 43],
    "popular_topics": [
      {"topic": "career_development", "count": 234},
      {"topic": "technical_skills", "count": 189},
      {"topic": "leadership", "count": 156}
    ]
  },
  "system_health": {
    "api_status": "healthy",
    "database_status": "healthy",
    "ai_service_status": "healthy",
    "document_processing": "healthy"
  }
}
```

### Manage Organization Settings

```http
PUT /admin/settings
Authorization: Bearer <admin_access_token>
Content-Type: application/json

{
  "features": {
    "explore_mentors": true,
    "document_search": true,
    "ai_buddy_enabled": true
  },
  "limits": {
    "daily_conversation_limit": 50,
    "max_document_size_mb": 10
  },
  "ai_settings": {
    "personality": "professional",
    "response_length": "medium",
    "enable_mentor_recommendations": true
  }
}
```

## Error Codes

### Common HTTP Status Codes

- **200 OK**: Request successful
- **201 Created**: Resource created successfully
- **400 Bad Request**: Invalid request data
- **401 Unauthorized**: Authentication required
- **403 Forbidden**: Insufficient permissions
- **404 Not Found**: Resource not found
- **429 Too Many Requests**: Rate limit exceeded
- **500 Internal Server Error**: Server error

### Error Response Format

```json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "The request contains invalid parameters",
    "details": {
      "field": "email",
      "issue": "Invalid email format"
    },
    "request_id": "req_12345"
  }
}
```

## Rate Limiting

- **Authentication**: 10 requests/minute
- **Chat messages**: 60 requests/minute
- **Document upload**: 5 requests/minute
- **Search**: 30 requests/minute

Rate limit headers:
- `X-RateLimit-Limit`: Request limit per window
- `X-RateLimit-Remaining`: Remaining requests
- `X-RateLimit-Reset`: Window reset time

## Webhooks

Register webhooks to receive real-time updates:

### User Interaction Events

```json
{
  "event_type": "user.message_sent",
  "timestamp": "2024-01-15T10:30:00Z",
  "data": {
    "user_id": "user_123",
    "conversation_id": "conv_456",
    "message_type": "user",
    "context": "career_guidance"
  }
}
```

### Feedback Events

```json
{
  "event_type": "feedback.submitted",
  "timestamp": "2024-01-15T10:35:00Z",
  "data": {
    "user_id": "user_123",
    "message_id": "msg_789",
    "feedback_type": "thumbs_up",
    "rating": 5
  }
}
```

## SDKs and Libraries

### JavaScript/TypeScript

```bash
npm install @ai-mentor-buddy/js-sdk
```

```javascript
import { AIMentorBuddy } from '@ai-mentor-buddy/js-sdk';

const client = new AIMentorBuddy({
  apiKey: 'your_api_key',
  baseUrl: 'https://api.your-domain.com'
});

const response = await client.chat.sendMessage({
  conversationId: 'conv_123',
  message: 'I need career advice'
});
```

### Python

```bash
pip install ai-mentor-buddy-python
```

```python
from ai_mentor_buddy import AIMentorBuddyClient

client = AIMentorBuddyClient(
    api_key='your_api_key',
    base_url='https://api.your-domain.com'
)

response = client.chat.send_message(
    conversation_id='conv_123',
    message='I need career advice'
)
```

## Support

- **Documentation**: [https://docs.ai-mentor-buddy.com](https://docs.ai-mentor-buddy.com)
- **API Status**: [https://status.ai-mentor-buddy.com](https://status.ai-mentor-buddy.com)
- **Support Email**: support@ai-mentor-buddy.com
