#!/usr/bin/env python3
"""
Database-Connected AI Mentor Buddy Demo
Enhanced demo that uses real PostgreSQL data instead of mock data
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import asyncpg
import uuid
import json
from datetime import datetime, timedelta
import random

# Database connection
DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/ai_mentor_buddy"

# Initialize FastAPI app
app = FastAPI(
    title="AI Mentor Buddy - Database Demo",
    description="Enhanced demo with real database integration",
    version="2.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database connection pool
db_pool = None

async def init_db():
    """Initialize database connection pool"""
    global db_pool
    db_pool = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=10)

async def get_db():
    """Get database connection from pool"""
    if not db_pool:
        raise HTTPException(status_code=500, detail="Database not initialized")
    async with db_pool.acquire() as connection:
        yield connection

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown
    if db_pool:
        await db_pool.close()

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

# Database functions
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
    async def get_mentors_for_matching(conn, user_role: str = "mentee") -> List[MentorProfile]:
        """Get mentors available for matching"""
        rows = await conn.fetch("""
            SELECT id, name, department, designation, bio, preferences, total_conversations
            FROM users 
            WHERE role = 'mentor' AND is_active = true
            ORDER BY total_conversations DESC, name
        """)
        
        mentors = []
        for row in rows:
            # Extract expertise from preferences or generate from department/designation
            preferences = row['preferences'] or {}
            if isinstance(preferences, str):
                try:
                    preferences = json.loads(preferences)
                except:
                    preferences = {}
            expertise = preferences.get('mentoring_focus', [])
            
            # Generate expertise based on role if not in preferences
            if not expertise:
                dept = row['department'] or ''
                designation = row['designation'] or ''
                expertise = DatabaseService._generate_expertise(dept, designation)
            
            # Generate match score (in real system, this would be AI-powered)
            match_score = round(random.uniform(0.75, 0.95), 2)
            
            mentors.append(MentorProfile(
                id=str(row['id']),
                name=row['name'],
                department=row['department'] or 'General',
                designation=row['designation'] or 'Senior Professional',
                bio=row['bio'] or 'Experienced professional ready to mentor',
                expertise=expertise,
                total_conversations=row['total_conversations'] or 0,
                match_score=match_score
            ))
        
        return mentors
    
    @staticmethod
    def _generate_expertise(department: str, designation: str) -> List[str]:
        """Generate expertise tags based on department and designation"""
        expertise_map = {
            'Engineering': ['technical_leadership', 'system_design', 'software_architecture', 'team_management'],
            'Product': ['product_strategy', 'user_research', 'roadmap_planning', 'stakeholder_management'],
            'Data Science': ['machine_learning', 'data_analysis', 'statistical_modeling', 'research_methods'],
            'Design': ['user_experience', 'design_thinking', 'prototyping', 'visual_design'],
            'Sales': ['client_relationship', 'negotiation', 'sales_strategy', 'business_development'],
            'Finance': ['financial_analysis', 'business_modeling', 'strategic_planning', 'risk_management'],
            'HR': ['talent_development', 'organizational_culture', 'performance_management', 'leadership_development'],
            'Marketing': ['growth_marketing', 'analytics', 'brand_strategy', 'digital_marketing'],
            'Operations': ['process_optimization', 'project_management', 'efficiency_improvement', 'cross_functional_leadership']
        }
        
        base_expertise = expertise_map.get(department, ['leadership', 'professional_development'])
        
        # Add leadership skills for senior roles
        if 'senior' in designation.lower() or 'director' in designation.lower() or 'lead' in designation.lower():
            base_expertise.extend(['leadership', 'strategic_thinking', 'team_building'])
        
        return base_expertise[:4]  # Return top 4 expertise areas
    
    @staticmethod
    async def get_user_conversations(conn, user_id: str) -> List[ConversationSummary]:
        """Get conversation history for a user"""
        rows = await conn.fetch("""
            SELECT id, title, message_count, last_activity, context_type
            FROM conversations 
            WHERE user_id = $1
            ORDER BY last_activity DESC
            LIMIT 10
        """, uuid.UUID(user_id))
        
        return [ConversationSummary(
            id=str(row['id']),
            title=row['title'] or 'Untitled Conversation',
            message_count=row['message_count'] or 0,
            last_activity=row['last_activity'],
            context_type=row['context_type'] or 'general'
        ) for row in rows]
    
    @staticmethod
    async def get_documents_for_context(conn, organization_id: str, user_role: str) -> List[Dict]:
        """Get relevant documents for AI context"""
        # Get organization_id from user if not provided
        if not organization_id:
            return []
            
        rows = await conn.fetch("""
            SELECT id, title, description, document_type, tags
            FROM documents 
            WHERE organization_id = $1 
            AND is_active = true 
            AND (is_public = true OR $2 = ANY(allowed_roles::text[]))
            ORDER BY created_at DESC
            LIMIT 5
        """, uuid.UUID(organization_id), user_role)
        
        return [{
            'id': str(row['id']),
            'title': row['title'],
            'description': row['description'],
            'type': row['document_type'],
            'tags': row['tags'] or []
        } for row in rows]
    
    @staticmethod
    async def create_conversation(conn, user_id: str, title: str, context_type: str = "general") -> str:
        """Create a new conversation"""
        # Get user's organization
        org_result = await conn.fetchrow("SELECT organization_id FROM users WHERE id = $1", uuid.UUID(user_id))
        if not org_result:
            raise HTTPException(status_code=404, detail="User not found")
        
        conv_id = await conn.fetchval("""
            INSERT INTO conversations (user_id, organization_id, title, context_type, message_count)
            VALUES ($1, $2, $3, $4, 0)
            RETURNING id
        """, uuid.UUID(user_id), org_result['organization_id'], title, context_type)
        
        return str(conv_id)
    
    @staticmethod
    async def add_message_to_conversation(conn, conversation_id: str, user_id: str, content: str, message_type: str = "user"):
        """Add a message to conversation"""
        await conn.execute("""
            INSERT INTO messages (conversation_id, user_id, message_type, content)
            VALUES ($1, $2, $3, $4)
        """, uuid.UUID(conversation_id), uuid.UUID(user_id), message_type, content)
        
        # Update conversation message count and last activity
        await conn.execute("""
            UPDATE conversations 
            SET message_count = message_count + 1, last_activity = NOW()
            WHERE id = $1
        """, uuid.UUID(conversation_id))
    
    @staticmethod
    async def get_platform_stats(conn) -> Dict[str, Any]:
        """Get platform statistics"""
        stats = await conn.fetchrow("""
            SELECT 
                (SELECT COUNT(*) FROM users WHERE is_active = true) as total_users,
                (SELECT COUNT(*) FROM users WHERE role = 'mentor' AND is_active = true) as total_mentors,
                (SELECT COUNT(*) FROM users WHERE role = 'mentee' AND is_active = true) as total_mentees,
                (SELECT COUNT(*) FROM conversations) as total_conversations,
                (SELECT COUNT(*) FROM messages WHERE message_type = 'ai') as total_ai_responses,
                (SELECT COUNT(*) FROM feedback WHERE feedback_type = 'thumbs_up') as positive_feedback,
                (SELECT COUNT(*) FROM feedback WHERE feedback_type = 'thumbs_down') as negative_feedback,
                (SELECT COUNT(*) FROM documents WHERE is_active = true) as total_documents,
                (SELECT COUNT(*) FROM organizations WHERE is_active = true) as total_organizations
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
            'total_documents': stats['total_documents'],
            'total_organizations': stats['total_organizations'],
            'positive_feedback': stats['positive_feedback'],
            'negative_feedback': stats['negative_feedback']
        }

# API Endpoints
@app.get("/")
async def root():
    return {
        "message": "AI Mentor Buddy - Database Demo",
        "version": "2.0.0",
        "status": "running with real database",
        "features": ["real_users", "database_integration", "live_data"]
    }

@app.get("/api/v1/users", response_model=List[UserProfile])
async def get_users(conn = Depends(get_db)):
    """Get all users from database"""
    return await DatabaseService.get_all_users(conn)

@app.get("/api/v1/mentors", response_model=List[MentorProfile])
async def get_mentors(user_role: str = "mentee", conn = Depends(get_db)):
    """Get available mentors for matching"""
    return await DatabaseService.get_mentors_for_matching(conn, user_role)

@app.get("/api/v1/users/{user_id}/conversations", response_model=List[ConversationSummary])
async def get_user_conversations(user_id: str, conn = Depends(get_db)):
    """Get conversation history for a user"""
    return await DatabaseService.get_user_conversations(conn, user_id)

@app.get("/api/v1/stats")
async def get_platform_stats(conn = Depends(get_db)):
    """Get platform statistics"""
    return await DatabaseService.get_platform_stats(conn)

@app.post("/api/v1/chat/message")
async def send_chat_message(message: ChatMessage, conn = Depends(get_db)):
    """Enhanced chat with database integration"""
    try:
        # Get user details
        user = await conn.fetchrow("SELECT * FROM users WHERE id = $1", uuid.UUID(message.user_id))
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Create or get conversation
        conversation_id = await DatabaseService.create_conversation(
            conn, message.user_id, f"Chat Session - {datetime.now().strftime('%Y-%m-%d %H:%M')}", message.context_type
        )
        
        # Add user message
        await DatabaseService.add_message_to_conversation(conn, conversation_id, message.user_id, message.message, "user")
        
        # Get relevant documents for context
        documents = await DatabaseService.get_documents_for_context(conn, str(user['organization_id']), user['role'])
        
        # Generate AI response with real context
        ai_response = await generate_contextual_response(message.message, user, documents, conn)
        
        # Add AI message
        await DatabaseService.add_message_to_conversation(conn, conversation_id, message.user_id, ai_response['content'], "ai")
        
        return {
            "message_id": str(uuid.uuid4()),
            "conversation_id": conversation_id,
            "ai_response": ai_response,
            "timestamp": datetime.now().isoformat(),
            "context_documents": documents[:2],  # Return top 2 relevant docs
            "user_context": {
                "name": user['name'],
                "role": user['role'],
                "department": user['department']
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")

async def generate_contextual_response(user_message: str, user: dict, documents: List[Dict], conn) -> Dict[str, Any]:
    """Generate AI response with real user and document context"""
    
    user_role = user['role']
    user_name = user['name']
    user_dept = user['department'] or 'General'
    
    message_lower = user_message.lower()
    
    # Context-aware responses based on real user data
    if user_role == "mentee":
        if any(word in message_lower for word in ["career", "advance", "promotion"]):
            response = f"Hi {user_name}! As someone in {user_dept}, I understand you're looking for career advancement. Here's what I recommend:\n\n"
            response += "🎯 **Career Development Strategy**:\n"
            response += f"• **Industry-Specific Growth**: In {user_dept}, focus on developing both technical and leadership skills\n"
            response += "• **Internal Opportunities**: Look for stretch projects that showcase your capabilities\n"
            response += "• **Skill Development**: Consider certifications relevant to your field\n"
            response += "• **Mentorship**: I can recommend experienced mentors from your organization\n\n"
            
            # Add document context if available
            if documents:
                response += "📚 **Relevant Resources**:\n"
                for doc in documents[:2]:
                    if 'career' in doc['title'].lower() or 'development' in doc['title'].lower():
                        response += f"• {doc['title']}: {doc['description']}\n"
            
            response += "\nWould you like me to find mentors in your area or help create a specific development plan?"
            
        elif any(word in message_lower for word in ["mentor", "find", "connect"]):
            # Get real mentors from database
            mentors = await DatabaseService.get_mentors_for_matching(conn, user_role)
            
            response = f"Perfect timing, {user_name}! I found several excellent mentors for you:\n\n"
            
            # Show top 3 mentors with real data
            for mentor in mentors[:3]:
                response += f"🌟 **{mentor.name}** - {mentor.designation}\n"
                response += f"• Department: {mentor.department}\n"
                response += f"• Expertise: {', '.join(mentor.expertise[:3])}\n"
                response += f"• Experience: {mentor.total_conversations} mentoring conversations\n"
                response += f"• Match Score: {mentor.match_score*100:.0f}%\n\n"
            
            response += "These recommendations are based on your profile and department alignment. Would you like me to help you connect with any of these mentors?"
            
        else:
            response = f"Hi {user_name}! I'm here to help you with your professional development in {user_dept}. "
            response += "I can assist with:\n\n• Career guidance and planning\n• Skill development recommendations\n• Mentor matching\n• Goal setting and tracking\n\nWhat specific area interests you most?"
    
    elif user_role == "mentor":
        if any(word in message_lower for word in ["mentee", "student", "help"]):
            response = f"Great to see you engaging, {user_name}! As a mentor in {user_dept}, here are effective strategies:\n\n"
            response += "🎯 **Proven Mentoring Approaches**:\n"
            response += "• **Goal-Oriented Sessions**: Help mentees set SMART objectives\n"
            response += "• **Regular Check-ins**: Schedule consistent progress reviews\n"
            response += "• **Knowledge Sharing**: Share real experiences and lessons learned\n"
            response += f"• **Domain Expertise**: Leverage your {user_dept} background\n\n"
            
            # Add relevant documents for mentors
            if documents:
                response += "📚 **Mentoring Resources Available**:\n"
                for doc in documents[:2]:
                    if any(word in doc['title'].lower() for word in ['mentor', 'leadership', 'development']):
                        response += f"• {doc['title']}: {doc['description']}\n"
            
            response += "\nWhat specific mentoring challenge are you facing?"
        else:
            response = f"Hello {user_name}! As an experienced professional in {user_dept}, you're making a real impact through mentoring. "
            response += "I can help you with:\n\n• Mentoring strategies and techniques\n• Mentee development planning\n• Resource recommendations\n• Progress tracking methods\n\nHow can I support your mentoring efforts today?"
    
    else:  # admin
        # Get real platform stats
        stats = await DatabaseService.get_platform_stats(conn)
        
        response = f"Welcome {user_name}! Here's your live platform overview:\n\n"
        response += "📊 **Current Platform Statistics**:\n"
        response += f"• Active Users: {stats['total_users']} ({stats['total_mentors']} mentors, {stats['total_mentees']} mentees)\n"
        response += f"• Total Conversations: {stats['total_conversations']}\n"
        response += f"• AI Responses Generated: {stats['total_ai_responses']}\n"
        response += f"• User Satisfaction: {stats['satisfaction_rate']}%\n"
        response += f"• Documents Available: {stats['total_documents']}\n"
        response += f"• Organizations: {stats['total_organizations']}\n\n"
        response += "What administrative task can I help you with?"
    
    return {
        "content": response,
        "confidence_score": round(random.uniform(0.85, 0.95), 2),
        "model": "database-enhanced-gpt-4",
        "context_used": len(documents),
        "user_personalization": True
    }

# Enhanced demo page with database integration
@app.get("/demo", response_class=HTMLResponse)
async def enhanced_demo_page():
    """Enhanced demo page with real database integration"""
    
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>AI Mentor Buddy - Database Demo</title>
        <style>
            body { 
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif; 
                margin: 0; 
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                min-height: 100vh; 
            }
            .container { 
                max-width: 500px; 
                margin: 0 auto; 
                background: white; 
                min-height: 100vh; 
                position: relative; 
            }
            .header { 
                background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); 
                color: white; 
                padding: 20px; 
                text-align: center; 
            }
            .header h1 { 
                margin: 0; 
                font-size: 22px; 
                font-weight: 600; 
            }
            .header .subtitle { 
                margin: 8px 0 0 0; 
                opacity: 0.9; 
                font-size: 13px; 
            }
            .badge {
                background: rgba(255,255,255,0.2);
                padding: 4px 12px;
                border-radius: 12px;
                font-size: 11px;
                margin-top: 8px;
                display: inline-block;
            }
            
            .user-selector {
                padding: 20px;
                border-bottom: 1px solid #e2e8f0;
                background: #f8fafc;
            }
            .user-selector h3 {
                margin: 0 0 15px 0;
                color: #1f2937;
                font-size: 16px;
            }
            .user-dropdown {
                width: 100%;
                padding: 12px;
                border: 2px solid #e2e8f0;
                border-radius: 8px;
                font-size: 14px;
                background: white;
            }
            .user-dropdown:focus {
                border-color: #6366f1;
                outline: none;
            }
            
            .stats-bar {
                background: #f1f5f9;
                padding: 15px 20px;
                border-bottom: 1px solid #e2e8f0;
                display: flex;
                justify-content: space-between;
                font-size: 12px;
                color: #64748b;
            }
            .stat-item {
                text-align: center;
            }
            .stat-number {
                font-size: 18px;
                font-weight: 700;
                color: #1f2937;
                display: block;
            }
            
            .onboarding { 
                padding: 30px 20px; 
                display: none;
            }
            .onboarding.active {
                display: block;
            }
            .onboarding-title { 
                font-size: 26px; 
                font-weight: 700; 
                color: #1f2937; 
                text-align: center; 
                margin-bottom: 25px; 
                line-height: 1.3; 
            }
            
            .quick-actions { 
                display: grid; 
                grid-template-columns: 1fr 1fr; 
                gap: 14px; 
                margin-bottom: 25px; 
            }
            .action-card { 
                background: #f8fafc; 
                border: 2px solid #e2e8f0; 
                border-radius: 16px; 
                padding: 18px; 
                cursor: pointer; 
                transition: all 0.3s ease; 
                text-align: left;
            }
            .action-card:hover { 
                border-color: #6366f1; 
                transform: translateY(-2px); 
                box-shadow: 0 8px 25px rgba(99, 102, 241, 0.15); 
            }
            .action-icon { 
                width: 44px; 
                height: 44px; 
                border-radius: 12px; 
                display: flex; 
                align-items: center; 
                justify-content: center; 
                margin-bottom: 10px; 
                font-size: 20px;
            }
            .action-title { 
                font-size: 15px; 
                font-weight: 600; 
                color: #1f2937; 
                margin-bottom: 4px; 
            }
            .action-desc { 
                font-size: 12px; 
                color: #64748b; 
                line-height: 1.4; 
            }
            
            .suggested-questions { 
                margin-bottom: 25px; 
            }
            .suggested-questions h3 { 
                font-size: 14px; 
                color: #64748b; 
                margin-bottom: 12px; 
            }
            .suggestion-pills { 
                display: flex; 
                gap: 8px; 
                flex-wrap: wrap; 
            }
            .suggestion-pill { 
                background: #f1f5f9; 
                border: 1px solid #e2e8f0; 
                border-radius: 20px; 
                padding: 8px 14px; 
                font-size: 12px; 
                color: #475569; 
                cursor: pointer; 
                transition: all 0.2s ease;
            }
            .suggestion-pill:hover { 
                background: #e2e8f0; 
            }
            
            .conversation-history {
                margin-bottom: 25px;
            }
            .conversation-history h3 {
                font-size: 14px;
                color: #64748b;
                margin-bottom: 12px;
            }
            .conversation-item {
                background: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 12px;
                margin-bottom: 8px;
                cursor: pointer;
                transition: all 0.2s ease;
            }
            .conversation-item:hover {
                border-color: #6366f1;
                background: #f0f4ff;
            }
            .conversation-title {
                font-size: 13px;
                font-weight: 600;
                color: #1f2937;
                margin-bottom: 4px;
            }
            .conversation-meta {
                font-size: 11px;
                color: #64748b;
            }
            
            .chat-area { 
                padding: 20px; 
                padding-bottom: 100px; 
                display: none;
            }
            .chat-area.active { 
                display: block; 
            }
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
            .message-meta {
                font-size: 10px;
                opacity: 0.7;
                margin-top: 4px;
            }
            .typing { 
                background: #f1f5f9; 
                padding: 16px; 
                border-radius: 16px; 
                border-bottom-left-radius: 4px; 
                max-width: 85%; 
                margin-bottom: 16px;
                display: none;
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
            .input-container:focus-within { 
                border-color: #6366f1; 
            }
            #chatInput { 
                background: transparent; 
                border: none; 
                outline: none; 
                flex: 1; 
                font-size: 15px; 
                color: #1f2937;
            }
            #chatInput::placeholder { 
                color: #9ca3af; 
            }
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
            .send-btn:hover { 
                background: #5b21b6; 
                transform: scale(1.05); 
            }
            .send-btn svg { 
                width: 16px; 
                height: 16px; 
                fill: white; 
            }
            
            .back-btn { 
                position: absolute; 
                top: 22px; 
                left: 20px; 
                background: rgba(255,255,255,0.2); 
                border: none; 
                border-radius: 50%; 
                width: 34px; 
                height: 34px; 
                display: flex; 
                align-items: center; 
                justify-content: center; 
                cursor: pointer;
                color: white;
                font-size: 16px;
                display: none;
            }
            .back-btn.active {
                display: flex;
            }
            
            .loading {
                opacity: 0.6;
                pointer-events: none;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <!-- Header -->
            <div class="header">
                <button class="back-btn" onclick="goBack()" id="backBtn">←</button>
                <h1>🤖 AI Mentor Buddy</h1>
                <div class="subtitle">Database-powered mentoring assistant</div>
                <div class="badge">🔗 Live Database Integration</div>
            </div>
            
            <!-- User Selector -->
            <div class="user-selector">
                <h3>Select User Profile:</h3>
                <select id="userSelector" class="user-dropdown" onchange="selectUser()">
                    <option value="">Loading users...</option>
                </select>
            </div>
            
            <!-- Live Stats -->
            <div class="stats-bar" id="statsBar">
                <div class="stat-item">
                    <span class="stat-number" id="totalUsers">-</span>
                    <span>Users</span>
                </div>
                <div class="stat-item">
                    <span class="stat-number" id="totalMentors">-</span>
                    <span>Mentors</span>
                </div>
                <div class="stat-item">
                    <span class="stat-number" id="totalConversations">-</span>
                    <span>Chats</span>
                </div>
                <div class="stat-item">
                    <span class="stat-number" id="satisfactionRate">-</span>
                    <span>Satisfaction</span>
                </div>
            </div>
            
            <!-- Onboarding Screen -->
            <div class="onboarding active" id="onboardingScreen">
                <h2 class="onboarding-title" id="onboardingTitle">Select a user profile to begin</h2>
                
                <!-- Quick Actions -->
                <div class="quick-actions" id="quickActionsGrid">
                    <!-- Will be populated dynamically -->
                </div>
                
                <!-- Conversation History -->
                <div class="conversation-history" id="conversationHistory" style="display: none;">
                    <h3>Recent conversations:</h3>
                    <div id="conversationList"></div>
                </div>
                
                <!-- Suggested Questions -->
                <div class="suggested-questions" id="suggestedQuestions">
                    <h3>Popular questions:</h3>
                    <div class="suggestion-pills" id="suggestionPills">
                        <!-- Will be populated dynamically -->
                    </div>
                </div>
            </div>
            
            <!-- Chat Area -->
            <div class="chat-area" id="chatArea">
                <div id="chatMessages"></div>
                <div class="typing" id="typingIndicator">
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
            let currentUser = null;
            let allUsers = [];
            let allMentors = [];
            let chatHistory = [];
            
            // Initialize the application
            document.addEventListener('DOMContentLoaded', async function() {
                await loadInitialData();
            });
            
            async function loadInitialData() {
                try {
                    // Load users and stats in parallel
                    const [users, stats] = await Promise.all([
                        fetch('/api/v1/users').then(r => r.json()),
                        fetch('/api/v1/stats').then(r => r.json())
                    ]);
                    
                    allUsers = users;
                    populateUserSelector(users);
                    updateStatsBar(stats);
                    
                } catch (error) {
                    console.error('Error loading initial data:', error);
                }
            }
            
            function populateUserSelector(users) {
                const selector = document.getElementById('userSelector');
                selector.innerHTML = '<option value="">Choose a user profile...</option>';
                
                // Group users by role
                const usersByRole = users.reduce((acc, user) => {
                    if (!acc[user.role]) acc[user.role] = [];
                    acc[user.role].push(user);
                    return acc;
                }, {});
                
                // Add options grouped by role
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
                document.getElementById('totalUsers').textContent = stats.total_users;
                document.getElementById('totalMentors').textContent = stats.total_mentors;
                document.getElementById('totalConversations').textContent = stats.total_conversations;
                document.getElementById('satisfactionRate').textContent = stats.satisfaction_rate + '%';
            }
            
            async function selectUser() {
                const selectedUserId = document.getElementById('userSelector').value;
                if (!selectedUserId) return;
                
                currentUser = allUsers.find(u => u.id === selectedUserId);
                if (!currentUser) return;
                
                document.getElementById('onboardingTitle').textContent = 
                    `Hello ${currentUser.name}! What would you like to do?`;
                
                // Load user-specific data
                await loadUserData();
                updateQuickActions();
                updateSuggestions();
            }
            
            async function loadUserData() {
                try {
                    // Load mentors and conversation history
                    const [mentors, conversations] = await Promise.all([
                        fetch('/api/v1/mentors?user_role=' + currentUser.role).then(r => r.json()),
                        fetch(`/api/v1/users/${currentUser.id}/conversations`).then(r => r.json())
                    ]);
                    
                    allMentors = mentors;
                    await showConversationHistory(conversations);
                    
                } catch (error) {
                    console.error('Error loading user data:', error);
                }
            }
            
            async function showConversationHistory(conversations) {
                const historyDiv = document.getElementById('conversationHistory');
                const listDiv = document.getElementById('conversationList');
                
                if (conversations.length > 0) {
                    historyDiv.style.display = 'block';
                    listDiv.innerHTML = conversations.slice(0, 3).map(conv => `
                        <div class="conversation-item" onclick="continueConversation('${conv.id}')">
                            <div class="conversation-title">${conv.title}</div>
                            <div class="conversation-meta">${conv.message_count} messages • ${formatDate(conv.last_activity)}</div>
                        </div>
                    `).join('');
                } else {
                    historyDiv.style.display = 'none';
                }
            }
            
            function updateQuickActions() {
                const actionsGrid = document.getElementById('quickActionsGrid');
                
                const roleActions = {
                    mentee: [
                        { icon: '🎯', title: 'Career Planning', desc: 'Get personalized career guidance', color: '#ddd6fe', bg: '#7c3aed', query: 'I need help with career planning and advancement' },
                        { icon: '🔍', title: 'Find Mentors', desc: 'Connect with experienced professionals', color: '#fecaca', bg: '#dc2626', query: 'I want to find a mentor in my field' },
                        { icon: '📚', title: 'Skill Development', desc: 'Learn about skill building strategies', color: '#fed7aa', bg: '#ea580c', query: 'How can I improve my professional skills?' },
                        { icon: '🎆', title: 'Goal Setting', desc: 'Create development objectives', color: '#bbf7d0', bg: '#059669', query: 'Help me set professional development goals' }
                    ],
                    mentor: [
                        { icon: '👥', title: 'Mentee Support', desc: 'Strategies for effective mentoring', color: '#ddd6fe', bg: '#7c3aed', query: 'How can I better support my mentees?' },
                        { icon: '📊', title: 'Mentoring Strategy', desc: 'Best practices and techniques', color: '#fed7aa', bg: '#ea580c', query: 'What are effective mentoring strategies?' },
                        { icon: '🎯', title: 'Goal Guidance', desc: 'Help mentees set objectives', color: '#bbf7d0', bg: '#059669', query: 'How do I help mentees set and achieve goals?' },
                        { icon: '📈', title: 'Track Progress', desc: 'Monitor development milestones', color: '#fde68a', bg: '#d97706', query: 'How can I track mentee progress effectively?' }
                    ],
                    admin: [
                        { icon: '📊', title: 'Platform Analytics', desc: 'View usage and engagement metrics', color: '#fed7aa', bg: '#ea580c', query: 'Show me current platform analytics' },
                        { icon: '👥', title: 'User Management', desc: 'Manage mentor-mentee relationships', color: '#bbf7d0', bg: '#059669', query: 'Help me manage platform users and relationships' },
                        { icon: '⚙️', title: 'Platform Settings', desc: 'Configure system settings', color: '#ddd6fe', bg: '#7c3aed', query: 'I need help with platform configuration' },
                        { icon: '📈', title: 'Usage Reports', desc: 'Generate platform reports', color: '#fde68a', bg: '#d97706', query: 'Generate a detailed platform usage report' }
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
            
            function updateSuggestions() {
                const pillsContainer = document.getElementById('suggestionPills');
                
                const roleSuggestions = {
                    mentee: [
                        'What career path should I choose?',
                        'How do I improve my resume?',
                        'Find me a mentor for leadership',
                        'Help with interview preparation'
                    ],
                    mentor: [
                        'Effective mentoring techniques?',
                        'How to give constructive feedback?',
                        'Setting mentee expectations',
                        'Time management for mentors'
                    ],
                    admin: [
                        'Platform health overview?',
                        'Monthly usage statistics',
                        'User engagement metrics',
                        'System configuration help'
                    ]
                };
                
                const suggestions = roleSuggestions[currentUser.role] || roleSuggestions.mentee;
                
                pillsContainer.innerHTML = suggestions.map(suggestion => `
                    <div class="suggestion-pill" onclick="startChat('${suggestion}')">${suggestion}</div>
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
                chatHistory = [];
            }
            
            function addMessage(content, isUser = false, meta = '') {
                const messagesContainer = document.getElementById('chatMessages');
                const messageDiv = document.createElement('div');
                messageDiv.className = `message ${isUser ? 'user' : 'assistant'}`;
                
                const contentDiv = document.createElement('div');
                contentDiv.textContent = content;
                messageDiv.appendChild(contentDiv);
                
                if (meta) {
                    const metaDiv = document.createElement('div');
                    metaDiv.className = 'message-meta';
                    metaDiv.textContent = meta;
                    messageDiv.appendChild(metaDiv);
                }
                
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
                    
                    // Show AI response with metadata
                    let meta = `Confidence: ${Math.round(data.ai_response.confidence_score * 100)}%`;
                    if (data.context_documents && data.context_documents.length > 0) {
                        meta += ` • Referenced: ${data.context_documents.length} documents`;
                    }
                    
                    addMessage(data.ai_response.content, false, meta);
                    
                } catch (error) {
                    hideTyping();
                    addMessage('Sorry, I encountered an error. Please try again.', false);
                    console.error('Error:', error);
                }
            }
            
            function handleKeyPress(event) {
                if (event.key === 'Enter') {
                    sendMessage();
                }
            }
            
            function formatDate(dateString) {
                const date = new Date(dateString);
                const now = new Date();
                const diffDays = Math.floor((now - date) / (1000 * 60 * 60 * 24));
                
                if (diffDays === 0) return 'Today';
                if (diffDays === 1) return 'Yesterday';
                if (diffDays < 7) return `${diffDays} days ago`;
                return date.toLocaleDateString();
            }
            
            function continueConversation(conversationId) {
                // In a full implementation, this would load the conversation history
                startChat();
            }
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Database-Enhanced AI Mentor Buddy Demo...")
    print("📍 Enhanced demo: http://localhost:8001/demo")
    print("📖 API docs: http://localhost:8001/docs")
    print("🗄️ Database: PostgreSQL with real data integration")
    print("⭐ Features: Live user profiles, real mentor matching, conversation history")
    print("")
    uvicorn.run(app, host="0.0.0.0", port=8001)
