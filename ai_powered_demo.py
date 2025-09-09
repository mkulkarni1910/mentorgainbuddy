#!/usr/bin/env python3
"""
AI-Powered AI Mentor Buddy Demo
Real OpenAI integration with contextual reasoning and follow-up questions
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from contextlib import asynccontextmanager
import asyncpg
import uuid
import json
import os
from datetime import datetime, timedelta
import random
from openai import AsyncOpenAI
import markdown
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configuration
DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/ai_mentor_buddy"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    print("⚠️  Warning: OPENAI_API_KEY not found in environment variables")
    print("📝 Please set it with: export OPENAI_API_KEY='your-key-here'")
    print("🔄 Using mock responses for now...")

# Initialize OpenAI client
openai_client = AsyncOpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

# Database connection pool
db_pool = None

async def init_db():
    """Initialize database connection pool"""
    global db_pool
    db_pool = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=10)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown
    if db_pool:
        await db_pool.close()

# Initialize FastAPI app
app = FastAPI(
    title="AI Mentor Buddy - AI Powered Demo",
    description="Real OpenAI integration with contextual reasoning",
    version="3.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

async def get_db():
    """Get database connection from pool"""
    if not db_pool:
        raise HTTPException(status_code=500, detail="Database not initialized")
    async with db_pool.acquire() as connection:
        yield connection

# Pydantic models
class UserProfile(BaseModel):
    id: str
    name: str
    email: str
    role: str
    department: str
    designation: str
    bio: str
    total_conversations: int

class MentorProfile(BaseModel):
    id: str
    name: str
    department: str
    designation: str
    bio: str
    expertise: List[str]
    total_conversations: int
    match_score: float = 0.0

class ConversationSummary(BaseModel):
    id: str
    title: str
    message_count: int
    last_activity: datetime
    context_type: str

class ChatMessage(BaseModel):
    message: str
    user_id: str
    context_type: str = "general"

class AIResponse(BaseModel):
    content: str
    formatted_content: str
    confidence_score: float
    model: str
    context_used: int
    user_personalization: bool
    follow_up_questions: List[str]
    reasoning: str

# AI Service for contextual responses
class AIService:
    
    @staticmethod
    async def build_user_context(conn, user: dict) -> dict:
        """Build comprehensive user context"""
        context = {
            "user": {
                "name": user['name'],
                "role": user['role'],
                "department": user['department'],
                "designation": user['designation'],
                "bio": user['bio'],
                "total_conversations": user['total_conversations']
            },
            "recent_conversations": [],
            "available_mentors": [],
            "relevant_documents": [],
            "platform_stats": {}
        }
        
        try:
            # Get recent conversations
            recent_convs = await conn.fetch("""
                SELECT title, context_type, message_count, last_activity
                FROM conversations 
                WHERE user_id = $1 
                ORDER BY last_activity DESC 
                LIMIT 3
            """, user['id'])
            
            context["recent_conversations"] = [
                {
                    "title": conv['title'],
                    "context": conv['context_type'],
                    "messages": conv['message_count'],
                    "last_activity": conv['last_activity'].isoformat() if conv['last_activity'] else None
                }
                for conv in recent_convs
            ]
            
            # Get available mentors for mentees
            if user['role'] == 'mentee':
                mentors = await conn.fetch("""
                    SELECT name, department, designation, bio, total_conversations
                    FROM users 
                    WHERE role = 'mentor' AND is_active = true 
                    ORDER BY total_conversations DESC 
                    LIMIT 5
                """)
                
                context["available_mentors"] = [
                    {
                        "name": mentor['name'],
                        "department": mentor['department'],
                        "designation": mentor['designation'],
                        "experience": mentor['total_conversations']
                    }
                    for mentor in mentors
                ]
            
            # Get relevant documents
            if user['organization_id']:
                docs = await conn.fetch("""
                    SELECT title, description, document_type, tags
                    FROM documents 
                    WHERE organization_id = $1 
                    AND is_active = true 
                    AND (is_public = true OR ($2 = ANY(SELECT jsonb_array_elements_text(allowed_roles))))
                    ORDER BY created_at DESC 
                    LIMIT 3
                """, user['organization_id'], user['role'])
                
                context["relevant_documents"] = [
                    {
                        "title": doc['title'],
                        "description": doc['description'],
                        "type": doc['document_type'],
                        "tags": doc['tags'] or []
                    }
                    for doc in docs
                ]
            
            # Get platform stats for admins
            if user['role'] == 'admin':
                stats = await conn.fetchrow("""
                    SELECT 
                        (SELECT COUNT(*) FROM users WHERE is_active = true) as total_users,
                        (SELECT COUNT(*) FROM users WHERE role = 'mentor' AND is_active = true) as total_mentors,
                        (SELECT COUNT(*) FROM conversations) as total_conversations,
                        (SELECT AVG(CASE WHEN feedback_type = 'thumbs_up' THEN 1 ELSE 0 END) * 100 FROM feedback) as satisfaction_rate
                """)
                
                if stats:
                    context["platform_stats"] = {
                        "total_users": stats['total_users'],
                        "total_mentors": stats['total_mentors'],
                        "total_conversations": stats['total_conversations'],
                        "satisfaction_rate": round(stats['satisfaction_rate'] or 0, 1)
                    }
        
        except Exception as e:
            print(f"Error building context: {e}")
        
        return context
    
    @staticmethod
    def create_system_prompt(user_context: dict) -> str:
        """Create a comprehensive system prompt with context"""
        user = user_context["user"]
        role = user["role"]
        
        base_prompt = f"""You are an AI Mentor Buddy, a specialized assistant for professional mentoring and development. You're helping {user['name']}, who is a {role} in the {user['department']} department working as a {user['designation']}.

USER CONTEXT:
- Name: {user['name']}
- Role: {role.title()}
- Department: {user['department']}
- Position: {user['designation']}
- Background: {user['bio']}
- Experience: {user['total_conversations']} previous conversations

"""

        # Add role-specific context
        if role == "mentee":
            base_prompt += """
MENTEE ASSISTANCE FOCUS:
- Career development and advancement strategies
- Skill building and learning paths
- Mentor connection and relationship building
- Goal setting and achievement planning
- Professional networking and growth opportunities

"""
            if user_context["available_mentors"]:
                base_prompt += "AVAILABLE MENTORS:\n"
                for mentor in user_context["available_mentors"][:3]:
                    base_prompt += f"- {mentor['name']}: {mentor['designation']} in {mentor['department']} ({mentor['experience']} sessions)\n"
                base_prompt += "\n"
                
        elif role == "mentor":
            base_prompt += """
MENTOR SUPPORT FOCUS:
- Effective mentoring strategies and techniques
- Mentee development planning and tracking
- Communication and feedback best practices
- Leadership and coaching skills enhancement
- Resource and tool recommendations

"""
        else:  # admin
            base_prompt += """
ADMIN SUPPORT FOCUS:
- Platform management and optimization
- User engagement and satisfaction metrics
- Mentoring program effectiveness
- System configuration and best practices
- Analytics and reporting insights

"""
            if user_context["platform_stats"]:
                stats = user_context["platform_stats"]
                base_prompt += f"""CURRENT PLATFORM METRICS:
- Total Users: {stats['total_users']}
- Active Mentors: {stats['total_mentors']}
- Total Conversations: {stats['total_conversations']}
- Satisfaction Rate: {stats['satisfaction_rate']}%

"""

        # Add conversation history context
        if user_context["recent_conversations"]:
            base_prompt += "RECENT CONVERSATION HISTORY:\n"
            for conv in user_context["recent_conversations"]:
                base_prompt += f"- {conv['title']} ({conv['context']} context, {conv['messages']} messages)\n"
            base_prompt += "\n"
        
        # Add document context
        if user_context["relevant_documents"]:
            base_prompt += "AVAILABLE ORGANIZATIONAL RESOURCES:\n"
            for doc in user_context["relevant_documents"]:
                base_prompt += f"- {doc['title']}: {doc['description']} ({doc['type']})\n"
            base_prompt += "\n"

        base_prompt += """
RESPONSE REQUIREMENTS:
1. **Contextual & Personalized**: Use the provided context to give highly relevant, personalized advice
2. **Well-Formatted**: Structure your response with clear headings, bullet points, and sections using Markdown
3. **Actionable**: Provide specific, actionable recommendations the user can implement
4. **Professional**: Maintain a supportive, professional, and encouraging tone
5. **Follow-up Ready**: Always end with 2-3 relevant follow-up questions to continue the conversation

RESPONSE FORMAT:
- Use proper Markdown formatting (##, ###, -, *, etc.)
- Include relevant emojis for visual appeal
- Structure information clearly with headings and lists
- Provide specific examples when helpful
- Always include a "Next Steps" or "Questions for You" section at the end

Remember: You're not just an information provider, you're a thoughtful mentor and advisor who understands the user's specific context and needs."""

        return base_prompt
    
    @staticmethod
    async def generate_ai_response(user_message: str, user_context: dict) -> AIResponse:
        """Generate AI response using OpenAI with full context"""
        
        if not openai_client:
            # Fallback response when OpenAI is not available
            return AIResponse(
                content="I'm currently in demo mode without AI integration. Please set your OPENAI_API_KEY to enable full AI capabilities.",
                formatted_content="<p>I'm currently in demo mode without AI integration. Please set your <code>OPENAI_API_KEY</code> to enable full AI capabilities.</p>",
                confidence_score=0.3,
                model="demo-mode",
                context_used=0,
                user_personalization=False,
                follow_up_questions=["How can I help you set up the AI integration?", "What specific features would you like to see?"],
                reasoning="No OpenAI API key configured"
            )
        
        try:
            system_prompt = AIService.create_system_prompt(user_context)
            
            # Create the conversation
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ]
            
            # Call OpenAI API
            response = await openai_client.chat.completions.create(
                model="gpt-4o-mini",  # Use the latest, cost-effective model
                messages=messages,
                temperature=0.7,
                max_tokens=800,
                presence_penalty=0.6,
                frequency_penalty=0.3
            )
            
            ai_content = response.choices[0].message.content
            
            # Extract follow-up questions from the response
            follow_up_questions = AIService.extract_follow_up_questions(ai_content)
            
            # Convert to HTML for display
            formatted_content = markdown.markdown(ai_content, extensions=['extra', 'codehilite'])
            
            return AIResponse(
                content=ai_content,
                formatted_content=formatted_content,
                confidence_score=0.95,
                model="gpt-4o-mini",
                context_used=len(user_context.get("relevant_documents", [])),
                user_personalization=True,
                follow_up_questions=follow_up_questions,
                reasoning=f"Generated contextual response for {user_context['user']['role']} using full user profile and organizational context"
            )
            
        except Exception as e:
            print(f"Error generating AI response: {e}")
            
            # Fallback response on error
            user_name = user_context["user"]["name"]
            user_role = user_context["user"]["role"]
            
            fallback_content = f"""## Hi {user_name}! 👋

I'm experiencing some technical difficulties with my AI processing, but I'm still here to help you as a {user_role}.

### How I Can Still Assist:
- **Career Guidance**: Share your goals and I'll provide structured advice
- **Resource Recommendations**: I can suggest relevant learning paths
- **Connection Opportunities**: Help you find mentors or mentees
- **Goal Setting**: Work through your professional development plans

### Let's Troubleshoot:
I encountered this error: `{str(e)[:100]}...`

Could you try rephrasing your question or asking something more specific?"""

            return AIResponse(
                content=fallback_content,
                formatted_content=markdown.markdown(fallback_content),
                confidence_score=0.6,
                model="fallback-mode",
                context_used=0,
                user_personalization=True,
                follow_up_questions=[
                    "What specific area of your career would you like to focus on?",
                    "Are you looking for mentor recommendations in your field?",
                    "Would you like help setting professional development goals?"
                ],
                reasoning="Fallback response due to AI processing error"
            )
    
    @staticmethod
    def extract_follow_up_questions(ai_response: str) -> List[str]:
        """Extract follow-up questions from AI response"""
        questions = []
        
        # Look for common question patterns in the response
        lines = ai_response.split('\n')
        for line in lines:
            line = line.strip()
            # Look for lines that end with question marks
            if line.endswith('?') and len(line) > 10 and len(line) < 100:
                # Clean up markdown formatting
                question = line.replace('*', '').replace('#', '').replace('-', '').strip()
                if question and question not in questions:
                    questions.append(question)
        
        # If no questions found in response, generate role-based follow-ups
        if not questions:
            questions = [
                "What specific area would you like to explore further?",
                "How can I help you take the next step?",
                "Would you like more detailed guidance on any of these points?"
            ]
        
        return questions[:3]  # Return max 3 questions

# Database functions (reuse from previous version)
class DatabaseService:
    
    @staticmethod
    async def get_all_users(conn) -> List[UserProfile]:
        """Get all users from database"""
        rows = await conn.fetch("""
            SELECT id, name, email, role, department, designation, bio, total_conversations
            FROM users 
            ORDER BY role, name
        """)
        
        return [UserProfile(
            id=str(row['id']),
            name=row['name'],
            email=row['email'],
            role=row['role'],
            department=row['department'] or 'General',
            designation=row['designation'] or 'Team Member',
            bio=row['bio'] or 'Professional team member',
            total_conversations=row['total_conversations'] or 0
        ) for row in rows]
    
    @staticmethod
    async def get_platform_stats(conn) -> Dict[str, Any]:
        """Get platform statistics"""
        try:
            stats = await conn.fetchrow("""
                SELECT 
                    (SELECT COUNT(*) FROM users WHERE is_active = true) as total_users,
                    (SELECT COUNT(*) FROM users WHERE role = 'mentor' AND is_active = true) as total_mentors,
                    (SELECT COUNT(*) FROM users WHERE role = 'mentee' AND is_active = true) as total_mentees,
                    (SELECT COUNT(*) FROM conversations) as total_conversations,
                    (SELECT COUNT(*) FROM messages WHERE message_type = 'ai') as total_ai_responses,
                    (SELECT COUNT(*) FROM feedback WHERE feedback_type = 'thumbs_up') as positive_feedback,
                    (SELECT COUNT(*) FROM feedback WHERE feedback_type = 'thumbs_down') as negative_feedback
            """)
            
            total_feedback = stats['positive_feedback'] + stats['negative_feedback']
            satisfaction_rate = (stats['positive_feedback'] / total_feedback * 100) if total_feedback > 0 else 0
            
            return {
                'total_users': stats['total_users'],
                'total_mentors': stats['total_mentors'], 
                'total_mentees': stats['total_mentees'],
                'total_conversations': stats['total_conversations'],
                'total_ai_responses': stats['total_ai_responses'],
                'satisfaction_rate': round(satisfaction_rate, 1),
                'positive_feedback': stats['positive_feedback'],
                'negative_feedback': stats['negative_feedback']
            }
        except:
            return {
                'total_users': 0,
                'total_mentors': 0,
                'total_mentees': 0,
                'total_conversations': 0,
                'total_ai_responses': 0,
                'satisfaction_rate': 0,
                'positive_feedback': 0,
                'negative_feedback': 0
            }

# API Endpoints
@app.get("/")
async def root():
    return {
        "message": "AI Mentor Buddy - AI Powered Demo",
        "version": "3.0.0",
        "status": "running with OpenAI integration",
        "features": ["real_ai", "contextual_responses", "follow_up_questions", "markdown_formatting"],
        "openai_configured": openai_client is not None
    }

@app.get("/api/v1/users", response_model=List[UserProfile])
async def get_users(conn = Depends(get_db)):
    """Get all users from database"""
    return await DatabaseService.get_all_users(conn)

@app.get("/api/v1/stats")
async def get_platform_stats(conn = Depends(get_db)):
    """Get platform statistics"""
    return await DatabaseService.get_platform_stats(conn)

@app.post("/api/v1/chat/message")
async def send_chat_message(message: ChatMessage, conn = Depends(get_db)):
    """AI-powered chat with full context and reasoning"""
    try:
        # Get user details
        user = await conn.fetchrow("SELECT * FROM users WHERE id = $1", uuid.UUID(message.user_id))
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Build comprehensive user context
        user_context = await AIService.build_user_context(conn, user)
        
        # Generate AI response with context
        ai_response = await AIService.generate_ai_response(message.message, user_context)
        
        return {
            "message_id": str(uuid.uuid4()),
            "conversation_id": str(uuid.uuid4()),
            "ai_response": ai_response.model_dump(),
            "timestamp": datetime.now().isoformat(),
            "user_context": {
                "name": user['name'],
                "role": user['role'],
                "department": user['department']
            }
        }
        
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        
        # Return error response
        return {
            "message_id": str(uuid.uuid4()),
            "conversation_id": str(uuid.uuid4()),
            "ai_response": {
                "content": f"I encountered an error processing your request: {str(e)[:100]}... Please try again.",
                "formatted_content": f"<p>I encountered an error processing your request: <code>{str(e)[:100]}...</code> Please try again.</p>",
                "confidence_score": 0.0,
                "model": "error-mode",
                "context_used": 0,
                "user_personalization": False,
                "follow_up_questions": ["Could you try rephrasing your question?", "What specific help do you need?"],
                "reasoning": "Error occurred during processing"
            },
            "timestamp": datetime.now().isoformat(),
            "user_context": {"name": "User", "role": "unknown", "department": "General"}
        }

@app.get("/demo", response_class=HTMLResponse)
async def ai_powered_demo():
    """AI-powered demo page with enhanced UI and markdown support"""
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>AI Mentor Buddy - AI Powered Demo</title>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/marked/4.3.0/marked.min.js"></script>
        <style>
            body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif; margin: 0; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }
            .container { max-width: 500px; margin: 0 auto; background: white; min-height: 100vh; position: relative; }
            .header { background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%); color: white; padding: 20px; text-align: center; position: relative; }
            .header h1 { margin: 0; font-size: 22px; font-weight: 600; }
            .header .subtitle { margin: 8px 0 0 0; opacity: 0.9; font-size: 13px; }
            .ai-badge { background: linear-gradient(135deg, #10b981 0%, #059669 100%); padding: 4px 12px; border-radius: 12px; font-size: 11px; margin-top: 8px; display: inline-block; animation: pulse 2s infinite; }
            @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.7; } }
            .user-selector { padding: 20px; border-bottom: 1px solid #e2e8f0; background: #f8fafc; }
            .user-selector h3 { margin: 0 0 15px 0; color: #1f2937; font-size: 16px; }
            .user-dropdown { width: 100%; padding: 12px; border: 2px solid #e2e8f0; border-radius: 8px; font-size: 14px; background: white; }
            .stats-bar { background: #f1f5f9; padding: 15px 20px; border-bottom: 1px solid #e2e8f0; display: flex; justify-content: space-between; font-size: 12px; color: #64748b; }
            .stat-item { text-align: center; }
            .stat-number { font-size: 18px; font-weight: 700; color: #1f2937; display: block; }
            .onboarding { padding: 30px 20px; display: none; }
            .onboarding.active { display: block; }
            .onboarding-title { font-size: 26px; font-weight: 700; color: #1f2937; text-align: center; margin-bottom: 25px; line-height: 1.3; }
            .quick-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 25px; }
            .action-card { background: #f8fafc; border: 2px solid #e2e8f0; border-radius: 16px; padding: 18px; cursor: pointer; transition: all 0.3s ease; text-align: left; }
            .action-card:hover { border-color: #3b82f6; transform: translateY(-2px); box-shadow: 0 8px 25px rgba(59, 130, 246, 0.15); }
            .action-icon { width: 44px; height: 44px; border-radius: 12px; display: flex; align-items: center; justify-content: center; margin-bottom: 10px; font-size: 20px; }
            .action-title { font-size: 15px; font-weight: 600; color: #1f2937; margin-bottom: 4px; }
            .action-desc { font-size: 12px; color: #64748b; line-height: 1.4; }
            .chat-area { padding: 20px; padding-bottom: 100px; display: none; }
            .chat-area.active { display: block; }
            .message { margin-bottom: 16px; padding: 0; max-width: 85%; }
            .message.user { margin-left: auto; }
            .message-bubble { padding: 12px 16px; border-radius: 16px; }
            .message.user .message-bubble { background: #3b82f6; color: white; border-bottom-right-radius: 4px; }
            .message.assistant .message-bubble { background: #f1f5f9; color: #1f2937; border-bottom-left-radius: 4px; }
            .message-meta { font-size: 10px; opacity: 0.7; margin-top: 4px; padding: 0 16px; }
            .follow-up-questions { margin-top: 12px; padding: 0 16px; }
            .follow-up-questions h4 { font-size: 12px; color: #64748b; margin: 8px 0 4px 0; text-transform: uppercase; font-weight: 600; }
            .follow-up-btn { background: #eff6ff; border: 1px solid #dbeafe; border-radius: 20px; padding: 8px 16px; margin: 4px 4px 4px 0; font-size: 12px; color: #1e40af; cursor: pointer; display: inline-block; transition: all 0.2s; }
            .follow-up-btn:hover { background: #dbeafe; border-color: #3b82f6; }
            .chat-input-area { position: fixed; bottom: 0; left: 50%; transform: translateX(-50%); width: 100%; max-width: 500px; background: white; border-top: 1px solid #e2e8f0; padding: 16px 20px; }
            .input-container { position: relative; background: #f8fafc; border: 2px solid #e2e8f0; border-radius: 24px; padding: 12px 20px; display: flex; align-items: center; gap: 12px; }
            #chatInput { background: transparent; border: none; outline: none; flex: 1; font-size: 15px; color: #1f2937; }
            .send-btn { background: #3b82f6; border: none; border-radius: 50%; width: 36px; height: 36px; display: flex; align-items: center; justify-content: center; cursor: pointer; transition: background 0.2s; }
            .send-btn:hover { background: #2563eb; }
            .back-btn { position: absolute; top: 22px; left: 20px; background: rgba(255,255,255,0.2); border: none; border-radius: 50%; width: 34px; height: 34px; display: none; color: white; cursor: pointer; }
            .back-btn.active { display: flex; align-items: center; justify-content: center; }
            .typing-indicator { display: none; padding: 12px 16px; }
            .typing-dots { display: inline-block; }
            .typing-dots span { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #94a3b8; margin: 0 2px; animation: typing 1.4s infinite both; }
            .typing-dots span:nth-child(2) { animation-delay: 0.2s; }
            .typing-dots span:nth-child(3) { animation-delay: 0.4s; }
            @keyframes typing { 0%, 60%, 100% { transform: translateY(0); } 30% { transform: translateY(-10px); } }
            
            /* Markdown styling */
            .assistant .message-bubble h1, .assistant .message-bubble h2 { font-size: 18px; font-weight: 700; margin: 16px 0 8px 0; color: #1f2937; }
            .assistant .message-bubble h3 { font-size: 16px; font-weight: 600; margin: 12px 0 6px 0; color: #374151; }
            .assistant .message-bubble ul, .assistant .message-bubble ol { margin: 8px 0; padding-left: 20px; }
            .assistant .message-bubble li { margin: 4px 0; }
            .assistant .message-bubble p { margin: 8px 0; line-height: 1.5; }
            .assistant .message-bubble code { background: #f3f4f6; padding: 2px 6px; border-radius: 4px; font-size: 13px; }
            .assistant .message-bubble strong { font-weight: 600; }
            .assistant .message-bubble em { font-style: italic; }
            .assistant .message-bubble blockquote { border-left: 4px solid #e5e7eb; padding-left: 16px; margin: 12px 0; font-style: italic; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <button class="back-btn" onclick="goBack()" id="backBtn">←</button>
                <h1>🤖 AI Mentor Buddy</h1>
                <div class="subtitle">Powered by OpenAI with contextual reasoning</div>
                <div class="ai-badge">✨ AI-Powered Responses</div>
            </div>
            
            <div class="user-selector">
                <h3>Select User Profile:</h3>
                <select id="userSelector" class="user-dropdown" onchange="selectUser()">
                    <option value="">Loading users...</option>
                </select>
            </div>
            
            <div class="stats-bar">
                <div class="stat-item"><span class="stat-number" id="totalUsers">-</span><span>Users</span></div>
                <div class="stat-item"><span class="stat-number" id="totalMentors">-</span><span>Mentors</span></div>
                <div class="stat-item"><span class="stat-number" id="totalConversations">-</span><span>Chats</span></div>
                <div class="stat-item"><span class="stat-number" id="satisfactionRate">-</span><span>Rating</span></div>
            </div>
            
            <div class="onboarding active" id="onboardingScreen">
                <h2 class="onboarding-title" id="onboardingTitle">Select a user profile to experience AI-powered mentoring</h2>
                <div class="quick-actions" id="quickActionsGrid"></div>
            </div>
            
            <div class="chat-area" id="chatArea">
                <div id="chatMessages"></div>
                <div class="message typing-indicator" id="typingIndicator">
                    <div class="message-bubble" style="background: #f1f5f9; color: #64748b;">
                        <div class="typing-dots">
                            <span></span><span></span><span></span>
                        </div>
                        AI is thinking...
                    </div>
                </div>
            </div>
            
            <div class="chat-input-area">
                <div class="input-container">
                    <input type="text" id="chatInput" placeholder="Ask me anything..." onkeypress="handleKeyPress(event)" />
                    <button class="send-btn" onclick="sendMessage()">➤</button>
                </div>
            </div>
        </div>
        
        <script>
            let currentUser = null;
            let allUsers = [];
            
            document.addEventListener('DOMContentLoaded', async function() {
                await loadInitialData();
            });
            
            async function loadInitialData() {
                try {
                    const [users, stats] = await Promise.all([
                        fetch('/api/v1/users').then(r => r.json()),
                        fetch('/api/v1/stats').then(r => r.json())
                    ]);
                    
                    allUsers = users;
                    populateUserSelector(users);
                    updateStatsBar(stats);
                } catch (error) {
                    console.error('Error loading data:', error);
                    document.getElementById('userSelector').innerHTML = '<option value="">Error loading users - please refresh</option>';
                }
            }
            
            function populateUserSelector(users) {
                const selector = document.getElementById('userSelector');
                selector.innerHTML = '<option value="">Choose a user profile...</option>';
                
                const usersByRole = users.reduce((acc, user) => {
                    if (!acc[user.role]) acc[user.role] = [];
                    acc[user.role].push(user);
                    return acc;
                }, {});
                
                ['mentee', 'mentor', 'admin'].forEach(role => {
                    if (usersByRole[role]) {
                        const optgroup = document.createElement('optgroup');
                        optgroup.label = role.charAt(0).toUpperCase() + role.slice(1) + 's';
                        usersByRole[role].forEach(user => {
                            const option = document.createElement('option');
                            option.value = user.id;
                            option.textContent = `${user.name} - ${user.designation}`;
                            optgroup.appendChild(option);
                        });
                        selector.appendChild(optgroup);
                    }
                });
            }
            
            function updateStatsBar(stats) {
                document.getElementById('totalUsers').textContent = stats.total_users || 0;
                document.getElementById('totalMentors').textContent = stats.total_mentors || 0;
                document.getElementById('totalConversations').textContent = stats.total_conversations || 0;
                document.getElementById('satisfactionRate').textContent = (stats.satisfaction_rate || 0) + '%';
            }
            
            function selectUser() {
                const selectedUserId = document.getElementById('userSelector').value;
                if (!selectedUserId) return;
                
                currentUser = allUsers.find(u => u.id === selectedUserId);
                if (!currentUser) return;
                
                document.getElementById('onboardingTitle').textContent = `Hello ${currentUser.name}! What would you like to explore today?`;
                updateQuickActions();
            }
            
            function updateQuickActions() {
                const actionsGrid = document.getElementById('quickActionsGrid');
                const roleActions = {
                    mentee: [
                        { icon: '🎯', title: 'Career Strategy', desc: 'Get personalized career advancement plan', color: '#ddd6fe', bg: '#7c3aed', query: 'I need help creating a career advancement strategy for my role in ' + currentUser.department },
                        { icon: '🔍', title: 'Find Mentors', desc: 'Connect with experienced professionals', color: '#fecaca', bg: '#dc2626', query: 'Help me find the right mentor for my career goals in ' + currentUser.department },
                        { icon: '📚', title: 'Skill Development', desc: 'Build relevant professional skills', color: '#fed7aa', bg: '#ea580c', query: 'What skills should I develop as a ' + currentUser.designation + ' to advance my career?' },
                        { icon: '🎆', title: 'Goal Setting', desc: 'Create SMART professional goals', color: '#bbf7d0', bg: '#059669', query: 'Help me set specific, measurable professional development goals' }
                    ],
                    mentor: [
                        { icon: '👥', title: 'Mentoring Excellence', desc: 'Advanced mentoring strategies', color: '#ddd6fe', bg: '#7c3aed', query: 'What are the most effective mentoring strategies for someone in ' + currentUser.department + '?' },
                        { icon: '📊', title: 'Progress Tracking', desc: 'Monitor mentee development', color: '#fed7aa', bg: '#ea580c', query: 'How can I effectively track and measure my mentees\\\' progress and growth?' },
                        { icon: '🎯', title: 'Goal Facilitation', desc: 'Help mentees achieve objectives', color: '#bbf7d0', bg: '#059669', query: 'What techniques work best for helping mentees set and achieve their goals?' },
                        { icon: '💡', title: 'Knowledge Transfer', desc: 'Share expertise effectively', color: '#fde68a', bg: '#d97706', query: 'How can I better share my ' + currentUser.department + ' expertise with mentees?' }
                    ],
                    admin: [
                        { icon: '📊', title: 'Platform Insights', desc: 'Analyze engagement metrics', color: '#fed7aa', bg: '#ea580c', query: 'Show me insights and recommendations based on our current platform analytics' },
                        { icon: '🚀', title: 'Growth Strategy', desc: 'Scale mentoring programs', color: '#bbf7d0', bg: '#059669', query: 'What strategies should we implement to grow our mentoring program?' },
                        { icon: '⚙️', title: 'Optimization', desc: 'Improve platform efficiency', color: '#ddd6fe', bg: '#7c3aed', query: 'How can we optimize our platform for better mentor-mentee matching?' },
                        { icon: '📈', title: 'Success Metrics', desc: 'Define and track KPIs', color: '#fde68a', bg: '#d97706', query: 'What metrics should we track to measure mentoring program success?' }
                    ]
                };
                
                const actions = roleActions[currentUser.role] || roleActions.mentee;
                actionsGrid.innerHTML = actions.map(action => `
                    <div class="action-card" onclick="startChat('${action.query}')">
                        <div class="action-icon" style="background: ${action.color}; color: ${action.bg};">${action.icon}</div>
                        <div class="action-title">${action.title}</div>
                        <div class="action-desc">${action.desc}</div>
                    </div>
                `).join('');
            }
            
            function startChat(initialMessage = '') {
                document.getElementById('onboardingScreen').classList.remove('active');
                document.getElementById('chatArea').classList.add('active');
                document.getElementById('backBtn').classList.add('active');
                document.getElementById('chatInput').focus();
                
                if (initialMessage) {
                    sendMessage(initialMessage);
                }
            }
            
            function goBack() {
                document.getElementById('onboardingScreen').classList.add('active');
                document.getElementById('chatArea').classList.remove('active');
                document.getElementById('backBtn').classList.remove('active');
                document.getElementById('chatMessages').innerHTML = '';
            }
            
            function showTyping() {
                document.getElementById('typingIndicator').style.display = 'block';
                document.getElementById('chatMessages').scrollTop = document.getElementById('chatMessages').scrollHeight;
            }
            
            function hideTyping() {
                document.getElementById('typingIndicator').style.display = 'none';
            }
            
            function addMessage(content, isUser = false, meta = '', followUpQuestions = []) {
                const messagesContainer = document.getElementById('chatMessages');
                const messageDiv = document.createElement('div');
                messageDiv.className = `message ${isUser ? 'user' : 'assistant'}`;
                
                const bubbleDiv = document.createElement('div');
                bubbleDiv.className = 'message-bubble';
                
                if (isUser) {
                    bubbleDiv.textContent = content;
                } else {
                    // Render markdown for AI responses
                    bubbleDiv.innerHTML = marked.parse(content);
                }
                
                messageDiv.appendChild(bubbleDiv);
                
                if (meta) {
                    const metaDiv = document.createElement('div');
                    metaDiv.className = 'message-meta';
                    metaDiv.textContent = meta;
                    messageDiv.appendChild(metaDiv);
                }
                
                if (!isUser && followUpQuestions.length > 0) {
                    const followUpDiv = document.createElement('div');
                    followUpDiv.className = 'follow-up-questions';
                    
                    const titleDiv = document.createElement('h4');
                    titleDiv.textContent = 'Continue the conversation:';
                    followUpDiv.appendChild(titleDiv);
                    
                    followUpQuestions.forEach(question => {
                        const btnDiv = document.createElement('div');
                        btnDiv.className = 'follow-up-btn';
                        btnDiv.textContent = question;
                        btnDiv.onclick = () => sendMessage(question);
                        followUpDiv.appendChild(btnDiv);
                    });
                    
                    messageDiv.appendChild(followUpDiv);
                }
                
                messagesContainer.appendChild(messageDiv);
                messagesContainer.scrollTop = messagesContainer.scrollHeight;
            }
            
            async function sendMessage(message = null) {
                if (!currentUser) {
                    alert('Please select a user profile first');
                    return;
                }
                
                const input = document.getElementById('chatInput');
                const messageText = message || input.value.trim();
                if (!messageText) return;
                
                addMessage(messageText, true);
                input.value = '';
                
                showTyping();
                
                try {
                    const response = await fetch('/api/v1/chat/message', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            message: messageText,
                            user_id: currentUser.id,
                            context_type: 'general'
                        })
                    });
                    
                    const data = await response.json();
                    hideTyping();
                    
                    let meta = `${data.ai_response.model} • Confidence: ${Math.round(data.ai_response.confidence_score * 100)}%`;
                    if (data.ai_response.context_used > 0) {
                        meta += ` • Used ${data.ai_response.context_used} docs`;
                    }
                    
                    addMessage(
                        data.ai_response.content, 
                        false, 
                        meta, 
                        data.ai_response.follow_up_questions || []
                    );
                    
                } catch (error) {
                    hideTyping();
                    addMessage('I encountered an error while processing your request. Please try again.', false, 'Error occurred');
                    console.error('Error:', error);
                }
            }
            
            function handleKeyPress(event) {
                if (event.key === 'Enter') {
                    sendMessage();
                }
            }
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting AI-Powered AI Mentor Buddy Demo...")
    print("📍 AI Demo: http://localhost:8003/demo")
    print("📖 API docs: http://localhost:8003/docs")
    print("🤖 OpenAI Integration:", "✅ Enabled" if openai_client else "❌ Disabled (set OPENAI_API_KEY)")
    print("⭐ Features: Real AI, contextual responses, follow-up questions, markdown formatting")
    print("")
    uvicorn.run(app, host="0.0.0.0", port=8003)
