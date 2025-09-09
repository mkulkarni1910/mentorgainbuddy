#!/usr/bin/env python3
"""
Minimal AI Mentor Buddy Demo
A simplified version to demonstrate core functionality quickly
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Optional
import uuid
import json
from datetime import datetime
import random

# Initialize FastAPI app
app = FastAPI(
    title="AI Mentor Buddy Demo",
    description="Quick demo of the AI mentor assistant",
    version="0.1.0"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, be more specific
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models for requests/responses
class ChatMessage(BaseModel):
    message: str
    user_role: str = "mentee"  # mentee, mentor, admin
    context_type: str = "general"

class ChatResponse(BaseModel):
    response: str
    message_id: str
    confidence_score: float
    referenced_documents: List[dict] = []
    suggested_actions: List[dict] = []

class WidgetConfig(BaseModel):
    widget_id: str = "ai-mentor-buddy-demo"
    title: str = "AI Mentor Assistant"
    subtitle: str = "Get instant help with mentoring questions"
    theme: dict = {
        "primary_color": "#2563eb",
        "secondary_color": "#64748b",
        "border_radius": "8px"
    }

# In-memory storage for demo (in production, use database)
conversations = {}
widget_sessions = {}

# Mock AI responses based on user role and context
def generate_mock_response(message: str, user_role: str, context_type: str) -> ChatResponse:
    """Generate a contextual mock response"""
    
    message_lower = message.lower()
    
    # Role-specific responses
    if user_role == "mentee":
        if any(word in message_lower for word in ["career", "job", "professional"]):
            responses = [
                "Great question about career development! Here are some key areas to focus on:\n\n1. **Skill Development**: Identify gaps in your current skillset\n2. **Networking**: Build relationships within your industry\n3. **Goal Setting**: Create clear, measurable career objectives\n\nWould you like me to help you create a personalized development plan?",
                "Career growth is a journey! Based on your question, I'd recommend:\n\n• **Assessment**: Evaluate your current position and desired role\n• **Learning Path**: Identify certifications or training needed\n• **Mentorship**: Find a mentor in your target area\n\nWhat specific career area interests you most?"
            ]
        elif any(word in message_lower for word in ["mentor", "find", "guidance"]):
            responses = [
                "Finding the right mentor is crucial! Here's how I can help:\n\n🔍 **Mentor Matching**: I can recommend mentors based on your goals\n📊 **Skills Analysis**: Match you with experts in your focus areas\n💼 **Industry Connections**: Connect you with professionals in your field\n\nWhat specific expertise or guidance are you looking for?",
                "I'd be happy to help you find a mentor! Let me suggest some matches based on your profile:\n\n• **Sarah Johnson** - Senior Software Architect (Leadership & Tech)\n• **Mike Chen** - Product Manager (Strategy & Growth)\n• **Dr. Lisa Park** - Data Science Director (ML & Analytics)\n\nWould you like me to provide more details about any of these mentors?"
            ]
        else:
            responses = [
                "That's an interesting question! As your AI mentor assistant, I'm here to help with:\n\n• Career guidance and planning\n• Skill development recommendations\n• Mentor matching and connections\n• Learning resource suggestions\n\nHow can I specifically support your professional growth today?",
                "I'm here to support your mentoring journey! Whether you need career advice, skill development guidance, or help finding the right mentor, I can assist.\n\nWhat aspect of your professional development would you like to focus on?"
            ]
    
    elif user_role == "mentor":
        if any(word in message_lower for word in ["mentee", "student", "guidance"]):
            responses = [
                "Excellent! Supporting mentees is what great mentors do. Here are some effective strategies:\n\n📋 **Structured Approach**: Create development plans with clear milestones\n🤝 **Active Listening**: Focus on understanding their goals and challenges\n💡 **Resource Sharing**: Provide relevant learning materials and opportunities\n\nWhat specific mentoring challenge are you facing?",
                "Mentoring is such a rewarding experience! Based on your question, here are some proven techniques:\n\n• **Goal Alignment**: Help mentees set SMART objectives\n• **Regular Check-ins**: Schedule consistent progress reviews\n• **Skill Transfer**: Share practical knowledge and experiences\n\nWould you like specific templates or frameworks for mentee development?"
            ]
        else:
            responses = [
                "Great to connect with a mentor! I can help you with:\n\n📚 **Mentoring Resources**: Best practices and frameworks\n👥 **Mentee Management**: Tools for tracking progress\n🎯 **Strategy Development**: Effective mentoring approaches\n\nWhat mentoring topic interests you most?",
                "As a mentor, you're making a real impact! I'm here to support you with:\n\n• Mentoring techniques and strategies\n• Mentee development planning\n• Resource recommendations\n• Progress tracking methods\n\nHow can I help enhance your mentoring effectiveness?"
            ]
    
    else:  # admin
        responses = [
            "Hello! As an admin, you have access to advanced features:\n\n⚙️ **Platform Management**: Configure system settings\n📊 **Analytics Dashboard**: View usage and engagement metrics\n👥 **User Management**: Oversee mentor-mentee relationships\n📁 **Content Management**: Upload and organize resources\n\nWhat administrative task can I help you with?",
            "Administrative access confirmed! I can assist with:\n\n• System configuration and settings\n• User management and permissions\n• Content and document management\n• Platform analytics and reporting\n\nWhich area would you like to explore?"
        ]
    
    # Select a random response
    selected_response = random.choice(responses)
    
    # Generate mock referenced documents based on context
    referenced_docs = []
    if context_type in ["career_guidance", "general"] and "career" in message_lower:
        referenced_docs = [
            {
                "id": "doc_123",
                "title": "Professional Development Guide 2024",
                "snippet": "Career advancement strategies for modern professionals...",
                "similarity_score": 0.85
            }
        ]
    
    # Generate suggested actions
    suggested_actions = []
    if user_role == "mentee" and any(word in message_lower for word in ["mentor", "find"]):
        suggested_actions = [
            {
                "type": "mentor_recommendation",
                "label": "View Recommended Mentors",
                "data": {"action": "show_mentors"}
            }
        ]
    
    return ChatResponse(
        response=selected_response,
        message_id=f"msg_{uuid.uuid4().hex[:8]}",
        confidence_score=round(random.uniform(0.75, 0.95), 2),
        referenced_documents=referenced_docs,
        suggested_actions=suggested_actions
    )

# API Endpoints
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "AI Mentor Buddy Demo API",
        "version": "0.1.0",
        "status": "running",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "api": "healthy",
            "demo_mode": "active"
        }
    }

@app.get("/api/v1/cta/widget-config")
async def get_widget_config():
    """Get widget configuration for CTA integration"""
    return WidgetConfig()

@app.post("/api/v1/cta/initialize-session")
async def initialize_session():
    """Initialize a new CTA session"""
    session_id = f"demo_session_{uuid.uuid4().hex[:8]}"
    
    widget_sessions[session_id] = {
        "created_at": datetime.now().isoformat(),
        "message_count": 0
    }
    
    return {
        "session_id": session_id,
        "welcome_message": "Hi! I'm your AI mentor assistant demo. I can help with career guidance, mentor recommendations, and professional development. How can I assist you today?",
        "quick_actions": [
            {"id": "find_mentor", "label": "Find a mentor", "category": "mentee"},
            {"id": "career_advice", "label": "Career guidance", "category": "general"},
            {"id": "skill_development", "label": "Skill development", "category": "general"},
            {"id": "goal_setting", "label": "Set goals", "category": "mentee"}
        ]
    }

@app.post("/api/v1/chat/message")
async def send_message(chat_message: ChatMessage):
    """Send a message and get AI response"""
    
    try:
        # Generate AI response
        ai_response = generate_mock_response(
            chat_message.message,
            chat_message.user_role,
            chat_message.context_type
        )
        
        return {
            "message_id": ai_response.message_id,
            "ai_response": {
                "content": ai_response.response,
                "confidence_score": ai_response.confidence_score,
                "referenced_documents": ai_response.referenced_documents,
                "suggested_actions": ai_response.suggested_actions
            },
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating response: {str(e)}")

@app.get("/api/v1/users/mentors/recommendations")
async def get_mentor_recommendations(expertise: str = None, department: str = None):
    """Get mentor recommendations"""
    
    # Mock mentor data
    mentors = [
        {
            "mentor_id": "mentor_001",
            "name": "Sarah Johnson",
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
        },
        {
            "mentor_id": "mentor_002", 
            "name": "Mike Chen",
            "department": "Product",
            "designation": "Senior Product Manager",
            "expertise": ["product_strategy", "user_research", "team_management"],
            "bio": "8+ years in product management with focus on user-centered design",
            "match_score": 0.87,
            "availability": "limited",
            "reasons": [
                "Product strategy expertise",
                "User research background",
                "Strong analytical skills"
            ]
        },
        {
            "mentor_id": "mentor_003",
            "name": "Dr. Lisa Park",
            "department": "Data Science", 
            "designation": "Data Science Director",
            "expertise": ["machine_learning", "data_analysis", "technical_leadership"],
            "bio": "12+ years in data science and analytics leadership",
            "match_score": 0.89,
            "availability": "available",
            "reasons": [
                "ML and AI expertise",
                "Technical leadership experience", 
                "Research background"
            ]
        }
    ]
    
    # Filter by expertise if provided
    if expertise:
        mentors = [m for m in mentors if expertise.lower() in [e.lower() for e in m["expertise"]]]
    
    return {
        "recommendations": mentors,
        "total_matches": len(mentors)
    }

# Demo page endpoint
@app.get("/demo", response_class=HTMLResponse)
async def demo_page():
    """Serve a simple demo page"""
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>AI Mentor Buddy Demo</title>
        <style>
            body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif; margin: 0; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }
            .container { max-width: 500px; margin: 0 auto; background: white; min-height: 100vh; position: relative; }
            .header { background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); color: white; padding: 20px; text-align: center; }
            .header h1 { margin: 0; font-size: 24px; font-weight: 600; }
            .header p { margin: 8px 0 0 0; opacity: 0.9; font-size: 14px; }
            
            .onboarding { padding: 30px 20px; }
            .onboarding-title { font-size: 28px; font-weight: 700; color: #1f2937; text-align: center; margin-bottom: 30px; line-height: 1.3; }
            
            .quick-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 30px; }
            .action-card { 
                background: #f8fafc; 
                border: 2px solid #e2e8f0; 
                border-radius: 16px; 
                padding: 20px; 
                cursor: pointer; 
                transition: all 0.3s ease; 
                text-align: left;
                position: relative;
                overflow: hidden;
            }
            .action-card:hover { 
                border-color: #6366f1; 
                transform: translateY(-2px); 
                box-shadow: 0 8px 25px rgba(99, 102, 241, 0.15); 
            }
            .action-card.selected {
                border-color: #6366f1;
                background: #f0f4ff;
            }
            .action-icon { 
                width: 48px; 
                height: 48px; 
                border-radius: 12px; 
                display: flex; 
                align-items: center; 
                justify-content: center; 
                margin-bottom: 12px; 
                font-size: 24px;
            }
            .action-title { font-size: 16px; font-weight: 600; color: #1f2937; margin-bottom: 4px; }
            .action-desc { font-size: 13px; color: #64748b; line-height: 1.4; }
            
            .suggested-questions { margin-bottom: 30px; }
            .suggested-questions h3 { font-size: 16px; color: #64748b; margin-bottom: 12px; }
            .suggestion-pills { display: flex; gap: 8px; flex-wrap: wrap; }
            .suggestion-pill { 
                background: #f1f5f9; 
                border: 1px solid #e2e8f0; 
                border-radius: 20px; 
                padding: 8px 16px; 
                font-size: 13px; 
                color: #475569; 
                cursor: pointer; 
                transition: all 0.2s ease;
            }
            .suggestion-pill:hover { background: #e2e8f0; }
            
            .chat-input-area { 
                position: fixed; 
                bottom: 0; 
                left: 50%; 
                transform: translateX(-50%); 
                width: 100%; 
                max-width: 500px; 
                background: white; 
                border-top: 1px solid #e2e8f0; 
                padding: 16px 20px; 
            }
            .input-container { 
                position: relative; 
                background: #f8fafc; 
                border: 2px solid #e2e8f0; 
                border-radius: 24px; 
                padding: 12px 20px; 
                display: flex; 
                align-items: center; 
                gap: 12px;
            }
            .input-container:focus-within { border-color: #6366f1; }
            #chatInput { 
                background: transparent; 
                border: none; 
                outline: none; 
                flex: 1; 
                font-size: 16px; 
                color: #1f2937;
            }
            #chatInput::placeholder { color: #9ca3af; }
            .send-btn { 
                background: #6366f1; 
                border: none; 
                border-radius: 50%; 
                width: 36px; 
                height: 36px; 
                display: flex; 
                align-items: center; 
                justify-content: center; 
                cursor: pointer; 
                transition: all 0.2s ease;
            }
            .send-btn:hover { background: #5b21b6; transform: scale(1.05); }
            .send-btn svg { width: 18px; height: 18px; fill: white; }
            
            .role-selector { 
                display: flex; 
                gap: 8px; 
                margin-bottom: 20px; 
                justify-content: center;
            }
            .role-btn { 
                background: #f1f5f9; 
                border: 1px solid #e2e8f0; 
                border-radius: 20px; 
                padding: 8px 16px; 
                font-size: 14px; 
                cursor: pointer; 
                transition: all 0.2s ease;
            }
            .role-btn.active { background: #6366f1; color: white; border-color: #6366f1; }
            
            .chat-area { 
                padding: 20px; 
                padding-bottom: 100px; 
                display: none;
            }
            .chat-area.active { display: block; }
            .message { 
                margin-bottom: 16px; 
                padding: 12px 16px; 
                border-radius: 16px; 
                max-width: 85%;
            }
            .message.user { 
                background: #6366f1; 
                color: white; 
                margin-left: auto; 
                border-bottom-right-radius: 4px;
            }
            .message.assistant { 
                background: #f1f5f9; 
                color: #1f2937; 
                border-bottom-left-radius: 4px;
                white-space: pre-wrap;
            }
            .typing { 
                background: #f1f5f9; 
                padding: 16px; 
                border-radius: 16px; 
                border-bottom-left-radius: 4px; 
                max-width: 85%; 
                margin-bottom: 16px;
            }
            .typing-dots { 
                display: flex; 
                gap: 4px;
            }
            .typing-dot { 
                width: 8px; 
                height: 8px; 
                border-radius: 50%; 
                background: #9ca3af; 
                animation: typing 1.4s infinite;
            }
            .typing-dot:nth-child(2) { animation-delay: 0.2s; }
            .typing-dot:nth-child(3) { animation-delay: 0.4s; }
            @keyframes typing {
                0%, 60%, 100% { opacity: 0.3; }
                30% { opacity: 1; }
            }
            
            .back-btn { 
                position: absolute; 
                top: 24px; 
                left: 20px; 
                background: rgba(255,255,255,0.2); 
                border: none; 
                border-radius: 50%; 
                width: 36px; 
                height: 36px; 
                display: flex; 
                align-items: center; 
                justify-content: center; 
                cursor: pointer;
                color: white;
                font-size: 18px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <!-- Header -->
            <div class="header">
                <button class="back-btn" onclick="goBack()" style="display: none;" id="backBtn">
                    ←
                </button>
                <h1>🤖 AI Mentor Buddy</h1>
                <p>Your intelligent career development assistant</p>
            </div>
            
            <!-- Onboarding Screen -->
            <div class="onboarding" id="onboardingScreen">
                <h2 class="onboarding-title">What would you like to do first?</h2>
                
                <!-- Role Selector -->
                <div class="role-selector">
                    <div class="role-btn active" data-role="mentee" onclick="selectRole('mentee')">Mentee</div>
                    <div class="role-btn" data-role="mentor" onclick="selectRole('mentor')">Mentor</div>
                    <div class="role-btn" data-role="admin" onclick="selectRole('admin')">Admin</div>
                </div>
                
                <!-- Quick Actions Grid -->
                <div class="quick-actions" id="quickActionsGrid">
                    <!-- Mentee Actions -->
                    <div class="action-card mentee-action" onclick="selectAction('career_planning', 'I need help with career planning')">
                        <div class="action-icon" style="background: #ddd6fe; color: #7c3aed;">🎯</div>
                        <div class="action-title">Career Planning</div>
                        <div class="action-desc">Get guidance on career paths and development</div>
                    </div>
                    
                    <div class="action-card mentee-action" onclick="selectAction('find_mentor', 'I want to find a mentor')">
                        <div class="action-icon" style="background: #fecaca; color: #dc2626;">🔍</div>
                        <div class="action-title">Find Mentor</div>
                        <div class="action-desc">Connect with experienced professionals</div>
                    </div>
                    
                    <div class="action-card mentee-action" onclick="selectAction('skill_development', 'How can I improve my skills?')">
                        <div class="action-icon" style="background: #fed7aa; color: #ea580c;">📚</div>
                        <div class="action-title">Skill Development</div>
                        <div class="action-desc">Learn about skill building strategies</div>
                    </div>
                    
                    <div class="action-card mentee-action" onclick="selectAction('goal_setting', 'Help me set professional goals')">
                        <div class="action-icon" style="background: #bbf7d0; color: #059669;">🎆</div>
                        <div class="action-title">Goal Setting</div>
                        <div class="action-desc">Create clear development objectives</div>
                    </div>
                    
                    <div class="action-card mentee-action" onclick="selectAction('interview_prep', 'I need interview preparation help')">
                        <div class="action-icon" style="background: #bfdbfe; color: #2563eb;">💼</div>
                        <div class="action-title">Interview Prep</div>
                        <div class="action-desc">Practice and preparation strategies</div>
                    </div>
                    
                    <div class="action-card mentee-action" onclick="selectAction('networking', 'How do I build my professional network?')">
                        <div class="action-icon" style="background: #fde68a; color: #d97706;">🤝</div>
                        <div class="action-title">Networking</div>
                        <div class="action-desc">Build meaningful connections</div>
                    </div>
                </div>
                
                <!-- Suggested Questions -->
                <div class="suggested-questions" id="suggestedQuestions">
                    <h3>Popular questions:</h3>
                    <div class="suggestion-pills" id="suggestionPills">
                        <!-- Dynamic content based on role -->
                    </div>
                </div>
            </div>
            
            <!-- Chat Area -->
            <div class="chat-area" id="chatArea">
                <div id="chatMessages"></div>
                <div class="typing" id="typingIndicator" style="display: none;">
                    <div class="typing-dots">
                        <div class="typing-dot"></div>
                        <div class="typing-dot"></div>
                        <div class="typing-dot"></div>
                    </div>
                </div>
            </div>
            
            <!-- Chat Input -->
            <div class="chat-input-area">
                <div class="input-container">
                    <input type="text" id="chatInput" placeholder="Ask me anything..." onkeypress="handleKeyPress(event)" />
                    <button class="send-btn" onclick="sendMessage()">
                        <svg viewBox="0 0 24 24">
                            <path d="M2,21L23,12L2,3V10L17,12L2,14V21Z" />
                        </svg>
                    </button>
                </div>
            </div>
        </div>
        
        <script>
            let currentRole = 'mentee';
            let chatHistory = [];
            
            // Role-specific data
            const roleData = {
                mentee: {
                    actions: [
                        { icon: '🎯', title: 'Career Planning', desc: 'Get guidance on career paths and development', bg: '#ddd6fe', color: '#7c3aed', query: 'I need help with career planning' },
                        { icon: '🔍', title: 'Find Mentor', desc: 'Connect with experienced professionals', bg: '#fecaca', color: '#dc2626', query: 'I want to find a mentor' },
                        { icon: '📚', title: 'Skill Development', desc: 'Learn about skill building strategies', bg: '#fed7aa', color: '#ea580c', query: 'How can I improve my skills?' },
                        { icon: '🎆', title: 'Goal Setting', desc: 'Create clear development objectives', bg: '#bbf7d0', color: '#059669', query: 'Help me set professional goals' },
                        { icon: '💼', title: 'Interview Prep', desc: 'Practice and preparation strategies', bg: '#bfdbfe', color: '#2563eb', query: 'I need interview preparation help' },
                        { icon: '🤝', title: 'Networking', desc: 'Build meaningful connections', bg: '#fde68a', color: '#d97706', query: 'How do I build my professional network?' }
                    ],
                    suggestions: [
                        'What career path should I choose?',
                        'How do I improve my resume?',
                        'Find me a tech mentor',
                        'Salary negotiation tips'
                    ]
                },
                mentor: {
                    actions: [
                        { icon: '👥', title: 'Mentee Management', desc: 'Tools for tracking mentee progress', bg: '#ddd6fe', color: '#7c3aed', query: 'How can I better support my mentees?' },
                        { icon: '📊', title: 'Mentoring Strategy', desc: 'Effective mentoring approaches', bg: '#fed7aa', color: '#ea580c', query: 'What are good mentoring strategies?' },
                        { icon: '🎯', title: 'Goal Setting', desc: 'Help mentees set objectives', bg: '#bbf7d0', color: '#059669', query: 'How do I help mentees set goals?' },
                        { icon: '📚', title: 'Resources', desc: 'Share learning materials', bg: '#fecaca', color: '#dc2626', query: 'What resources should I share?' },
                        { icon: '⚡', title: 'Best Practices', desc: 'Proven mentoring techniques', bg: '#bfdbfe', color: '#2563eb', query: 'What are mentoring best practices?' },
                        { icon: '📈', title: 'Track Progress', desc: 'Monitor development milestones', bg: '#fde68a', color: '#d97706', query: 'How do I track mentee progress?' }
                    ],
                    suggestions: [
                        'Mentoring best practices?',
                        'How to give effective feedback?',
                        'Setting mentee goals',
                        'Time management for mentors'
                    ]
                },
                admin: {
                    actions: [
                        { icon: '⚙️', title: 'Platform Settings', desc: 'Configure system settings', bg: '#ddd6fe', color: '#7c3aed', query: 'Show me platform configuration options' },
                        { icon: '📊', title: 'Analytics', desc: 'View usage and engagement metrics', bg: '#fed7aa', color: '#ea580c', query: 'What are the platform usage statistics?' },
                        { icon: '👥', title: 'User Management', desc: 'Manage mentor-mentee relationships', bg: '#bbf7d0', color: '#059669', query: 'How do I manage users on the platform?' },
                        { icon: '📁', title: 'Content Management', desc: 'Upload and organize resources', bg: '#fecaca', color: '#dc2626', query: 'How do I manage platform content?' },
                        { icon: '🔒', title: 'Security Settings', desc: 'Access controls and permissions', bg: '#bfdbfe', color: '#2563eb', query: 'Show me security and permission settings' },
                        { icon: '📈', title: 'Reports', desc: 'Generate platform reports', bg: '#fde68a', color: '#d97706', query: 'Generate a platform usage report' }
                    ],
                    suggestions: [
                        'Platform health status?',
                        'Monthly usage report',
                        'User engagement metrics',
                        'System configuration'
                    ]
                }
            };
            
            function selectRole(role) {
                currentRole = role;
                
                // Update role buttons
                document.querySelectorAll('.role-btn').forEach(btn => {
                    btn.classList.remove('active');
                    if (btn.dataset.role === role) {
                        btn.classList.add('active');
                    }
                });
                
                // Update actions
                updateQuickActions();
                updateSuggestions();
            }
            
            function updateQuickActions() {
                const actionsGrid = document.getElementById('quickActionsGrid');
                const actions = roleData[currentRole].actions;
                
                actionsGrid.innerHTML = actions.map(action => `
                    <div class="action-card" onclick="selectAction('${action.title.toLowerCase().replace(' ', '_')}', '${action.query}')">
                        <div class="action-icon" style="background: ${action.bg}; color: ${action.color};">${action.icon}</div>
                        <div class="action-title">${action.title}</div>
                        <div class="action-desc">${action.desc}</div>
                    </div>
                `).join('');
            }
            
            function updateSuggestions() {
                const pillsContainer = document.getElementById('suggestionPills');
                const suggestions = roleData[currentRole].suggestions;
                
                pillsContainer.innerHTML = suggestions.map(suggestion => `
                    <div class="suggestion-pill" onclick="startChat('${suggestion}')">${suggestion}</div>
                `).join('');
            }
            
            function selectAction(actionType, query) {
                startChat(query);
            }
            
            function startChat(initialMessage = '') {
                // Hide onboarding, show chat
                document.getElementById('onboardingScreen').style.display = 'none';
                document.getElementById('chatArea').classList.add('active');
                document.getElementById('backBtn').style.display = 'block';
                
                // Focus input
                document.getElementById('chatInput').focus();
                
                // Send initial message if provided
                if (initialMessage) {
                    sendMessage(initialMessage);
                }
            }
            
            function goBack() {
                // Show onboarding, hide chat
                document.getElementById('onboardingScreen').style.display = 'block';
                document.getElementById('chatArea').classList.remove('active');
                document.getElementById('backBtn').style.display = 'none';
                
                // Clear chat
                document.getElementById('chatMessages').innerHTML = '';
                chatHistory = [];
            }
            
            function addMessage(content, isUser = false) {
                const messagesContainer = document.getElementById('chatMessages');
                const messageDiv = document.createElement('div');
                messageDiv.className = `message ${isUser ? 'user' : 'assistant'}`;
                messageDiv.textContent = content;
                messagesContainer.appendChild(messageDiv);
                messagesContainer.scrollTop = messagesContainer.scrollHeight;
            }
            
            function showTyping() {
                document.getElementById('typingIndicator').style.display = 'block';
                const chatArea = document.getElementById('chatMessages');
                chatArea.scrollTop = chatArea.scrollHeight;
            }
            
            function hideTyping() {
                document.getElementById('typingIndicator').style.display = 'none';
            }
            
            async function sendMessage(message = null) {
                const input = document.getElementById('chatInput');
                const messageText = message || input.value.trim();
                
                if (!messageText) return;
                
                // Add user message
                addMessage(messageText, true);
                
                // Clear input
                input.value = '';
                
                // Show typing
                showTyping();
                
                try {
                    const response = await fetch('/api/v1/chat/message', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            message: messageText,
                            user_role: currentRole,
                            context_type: 'general'
                        })
                    });
                    
                    const data = await response.json();
                    
                    // Hide typing
                    hideTyping();
                    
                    // Add AI response
                    addMessage(data.ai_response.content);
                    
                } catch (error) {
                    hideTyping();
                    addMessage('Sorry, I encountered an error. Please try again.');
                }
            }
            
            function handleKeyPress(event) {
                if (event.key === 'Enter') {
                    sendMessage();
                }
            }
            
            // Initialize the page
            document.addEventListener('DOMContentLoaded', function() {
                updateQuickActions();
                updateSuggestions();
            });
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

# Run the server
if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting AI Mentor Buddy Demo Server...")
    print("📍 Demo page: http://localhost:8000/demo")
    print("📖 API docs: http://localhost:8000/docs")
    print("⭐ Try the interactive chat demo!")
    print("")
    print("Press Ctrl+C to stop the server")
    print("")
    uvicorn.run(app, host="0.0.0.0", port=8000)
