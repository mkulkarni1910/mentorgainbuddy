"""Chat and conversation endpoints for AI Mentor Buddy"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel, validator
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import uuid
import asyncio

from core.config import get_settings
from core.database import get_db
from models.database import (
    User, Conversation, Message, MessageType, ConversationStatus,
    UserRole, Feedback, FeedbackType
)
from api.v1.auth import get_current_user
from services.ai_service import AIService
from services.rate_limiter import RateLimiter
from services.content_filter import ContentFilter

settings = get_settings()
router = APIRouter()

# Pydantic models
class MessageRequest(BaseModel):
    content: str
    conversation_id: Optional[str] = None
    context_type: Optional[str] = "general"
    context_metadata: Optional[Dict[str, Any]] = {}
    
    @validator('content')
    def validate_content(cls, v):
        if not v or not v.strip():
            raise ValueError('Message content cannot be empty')
        if len(v) > settings.MAX_MESSAGE_LENGTH:
            raise ValueError(f'Message too long. Maximum {settings.MAX_MESSAGE_LENGTH} characters allowed')
        return v.strip()

class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    content: str
    message_type: MessageType
    ai_model: Optional[str]
    confidence_score: Optional[float]
    referenced_documents: List[Dict[str, Any]]
    referenced_profiles: List[Dict[str, Any]]
    created_at: datetime
    feedback: Optional[Dict[str, str]] = None

class ConversationResponse(BaseModel):
    id: str
    title: Optional[str]
    status: ConversationStatus
    context_type: Optional[str]
    context_metadata: Dict[str, Any]
    message_count: int
    last_activity: datetime
    created_at: datetime
    messages: Optional[List[MessageResponse]] = None

class FeedbackRequest(BaseModel):
    message_id: str
    feedback_type: FeedbackType
    comment: Optional[str] = None
    context_helpful: Optional[bool] = None
    accuracy_rating: Optional[int] = None
    
    @validator('accuracy_rating')
    def validate_rating(cls, v):
        if v is not None and (v < 1 or v > 5):
            raise ValueError('Accuracy rating must be between 1 and 5')
        return v

# Helper functions
def check_daily_usage_limit(user: User, db: Session) -> bool:
    """Check if user has exceeded daily conversation limit"""
    today = datetime.now().date()
    if user.last_conversation_date and user.last_conversation_date.date() == today:
        return user.daily_conversation_count < settings.DAILY_CONVERSATION_LIMIT
    return True

def increment_daily_usage(user: User, db: Session):
    """Increment user's daily conversation count"""
    today = datetime.now().date()
    if user.last_conversation_date and user.last_conversation_date.date() == today:
        user.daily_conversation_count += 1
    else:
        user.daily_conversation_count = 1
    
    user.last_conversation_date = datetime.now()
    user.total_conversations += 1
    db.commit()

# Chat endpoints
@router.post("/message", response_model=MessageResponse)
async def send_message(
    message_request: MessageRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Send a message to AI buddy and get response"""
    
    # Check rate limiting
    rate_limiter = RateLimiter()
    if not await rate_limiter.check_rate_limit(str(current_user.id), "message"):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait before sending another message."
        )
    
    # Check daily usage limit
    if not check_daily_usage_limit(current_user, db):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily conversation limit of {settings.DAILY_CONVERSATION_LIMIT} messages reached"
        )
    
    # Content filtering
    content_filter = ContentFilter()
    if not await content_filter.is_content_safe(message_request.content):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message content violates community guidelines"
        )
    
    try:
        # Get or create conversation
        conversation = None
        if message_request.conversation_id:
            conversation = db.query(Conversation).filter(
                Conversation.id == message_request.conversation_id,
                Conversation.user_id == current_user.id,
                Conversation.status == ConversationStatus.ACTIVE
            ).first()
            
            if not conversation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation not found or inactive"
                )
        else:
            # Create new conversation
            conversation = Conversation(
                user_id=current_user.id,
                organization_id=current_user.organization_id,
                context_type=message_request.context_type,
                context_metadata=message_request.context_metadata or {},
                status=ConversationStatus.ACTIVE
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
        
        # Save user message
        user_message = Message(
            conversation_id=conversation.id,
            user_id=current_user.id,
            message_type=MessageType.USER,
            content=message_request.content
        )
        db.add(user_message)
        db.commit()
        db.refresh(user_message)
        
        # Get conversation history for context
        conversation_history = db.query(Message).filter(
            Message.conversation_id == conversation.id
        ).order_by(Message.created_at.desc()).limit(settings.MAX_CONVERSATION_HISTORY).all()
        
        # Initialize AI service
        ai_service = AIService()
        
        # Generate AI response
        ai_response = await ai_service.generate_response(
            user_message=message_request.content,
            conversation_history=[msg.content for msg in reversed(conversation_history[:-1])],  # Exclude current message
            user_context={
                "user_id": str(current_user.id),
                "role": current_user.role.value,
                "organization_id": str(current_user.organization_id),
                "name": current_user.name,
                "department": current_user.department,
                "preferences": current_user.preferences
            },
            context_type=message_request.context_type,
            context_metadata=message_request.context_metadata
        )
        
        # Save AI response
        ai_message = Message(
            conversation_id=conversation.id,
            user_id=current_user.id,  # Associate with user for tracking
            message_type=MessageType.AI,
            content=ai_response["response"],
            ai_model=ai_response.get("model"),
            prompt_tokens=ai_response.get("prompt_tokens"),
            completion_tokens=ai_response.get("completion_tokens"),
            referenced_documents=ai_response.get("referenced_documents", []),
            referenced_profiles=ai_response.get("referenced_profiles", []),
            confidence_score=ai_response.get("confidence_score")
        )
        db.add(ai_message)
        
        # Update conversation metadata
        conversation.message_count = db.query(Message).filter(
            Message.conversation_id == conversation.id
        ).count() + 1  # +1 for the AI message we're about to add
        
        conversation.last_activity = datetime.now()
        
        # Auto-generate conversation title if it's the first exchange
        if not conversation.title and conversation.message_count <= 2:
            conversation.title = await ai_service.generate_conversation_title(
                message_request.content,
                ai_response["response"]
            )
        
        db.commit()
        db.refresh(ai_message)
        
        # Increment usage counters
        increment_daily_usage(current_user, db)
        
        # Schedule background tasks
        background_tasks.add_task(
            log_conversation_metrics,
            str(conversation.id),
            str(current_user.id),
            ai_response.get("model"),
            ai_response.get("prompt_tokens", 0),
            ai_response.get("completion_tokens", 0)
        )
        
        return MessageResponse(
            id=str(ai_message.id),
            conversation_id=str(conversation.id),
            content=ai_message.content,
            message_type=ai_message.message_type,
            ai_model=ai_message.ai_model,
            confidence_score=ai_message.confidence_score,
            referenced_documents=ai_message.referenced_documents or [],
            referenced_profiles=ai_message.referenced_profiles or [],
            created_at=ai_message.created_at
        )
        
    except Exception as e:
        # Log error and return generic error message
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error processing message for user {current_user.id}: {str(e)}")
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Sorry, I'm having trouble processing your message right now. Please try again."
        )

@router.get("/conversations", response_model=List[ConversationResponse])
async def get_conversations(
    limit: int = 20,
    offset: int = 0,
    status: Optional[ConversationStatus] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's conversation history"""
    
    query = db.query(Conversation).filter(
        Conversation.user_id == current_user.id
    )
    
    if status:
        query = query.filter(Conversation.status == status)
    
    conversations = query.order_by(Conversation.last_activity.desc()).offset(offset).limit(limit).all()
    
    return [
        ConversationResponse(
            id=str(conv.id),
            title=conv.title,
            status=conv.status,
            context_type=conv.context_type,
            context_metadata=conv.context_metadata or {},
            message_count=conv.message_count,
            last_activity=conv.last_activity,
            created_at=conv.created_at
        ) for conv in conversations
    ]

@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: str,
    include_messages: bool = True,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific conversation with messages"""
    
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    messages = None
    if include_messages:
        message_records = db.query(Message).filter(
            Message.conversation_id == conversation.id
        ).order_by(Message.created_at).all()
        
        messages = []
        for msg in message_records:
            # Get feedback for this message if it exists
            feedback = db.query(Feedback).filter(Feedback.message_id == msg.id).first()
            feedback_data = None
            if feedback:
                feedback_data = {
                    "type": feedback.feedback_type.value,
                    "comment": feedback.comment
                }
            
            messages.append(MessageResponse(
                id=str(msg.id),
                conversation_id=str(conversation.id),
                content=msg.content,
                message_type=msg.message_type,
                ai_model=msg.ai_model,
                confidence_score=msg.confidence_score,
                referenced_documents=msg.referenced_documents or [],
                referenced_profiles=msg.referenced_profiles or [],
                created_at=msg.created_at,
                feedback=feedback_data
            ))
    
    return ConversationResponse(
        id=str(conversation.id),
        title=conversation.title,
        status=conversation.status,
        context_type=conversation.context_type,
        context_metadata=conversation.context_metadata or {},
        message_count=conversation.message_count,
        last_activity=conversation.last_activity,
        created_at=conversation.created_at,
        messages=messages
    )

@router.put("/conversations/{conversation_id}/status")
async def update_conversation_status(
    conversation_id: str,
    new_status: ConversationStatus,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update conversation status (pause, resume, end)"""
    
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    conversation.status = new_status
    conversation.last_activity = datetime.now()
    db.commit()
    
    return {"message": f"Conversation status updated to {new_status.value}"}

@router.post("/feedback")
async def submit_feedback(
    feedback_request: FeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Submit feedback for an AI response"""
    
    # Verify message exists and belongs to user
    message = db.query(Message).join(Conversation).filter(
        Message.id == feedback_request.message_id,
        Conversation.user_id == current_user.id,
        Message.message_type == MessageType.AI
    ).first()
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AI message not found"
        )
    
    # Check if feedback already exists
    existing_feedback = db.query(Feedback).filter(
        Feedback.message_id == feedback_request.message_id,
        Feedback.user_id == current_user.id
    ).first()
    
    if existing_feedback:
        # Update existing feedback
        existing_feedback.feedback_type = feedback_request.feedback_type
        existing_feedback.comment = feedback_request.comment
        existing_feedback.context_helpful = feedback_request.context_helpful
        existing_feedback.accuracy_rating = feedback_request.accuracy_rating
        db.commit()
        
        return {"message": "Feedback updated successfully"}
    else:
        # Create new feedback
        feedback = Feedback(
            message_id=feedback_request.message_id,
            user_id=current_user.id,
            feedback_type=feedback_request.feedback_type,
            comment=feedback_request.comment,
            context_helpful=feedback_request.context_helpful,
            accuracy_rating=feedback_request.accuracy_rating
        )
        db.add(feedback)
        db.commit()
        
        return {"message": "Feedback submitted successfully"}

@router.get("/usage")
async def get_usage_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's usage statistics"""
    
    today = datetime.now().date()
    daily_count = 0
    
    if current_user.last_conversation_date and current_user.last_conversation_date.date() == today:
        daily_count = current_user.daily_conversation_count
    
    return {
        "daily_messages_used": daily_count,
        "daily_limit": settings.DAILY_CONVERSATION_LIMIT,
        "total_conversations": current_user.total_conversations,
        "remaining_today": max(0, settings.DAILY_CONVERSATION_LIMIT - daily_count)
    }

# Background task functions
async def log_conversation_metrics(
    conversation_id: str,
    user_id: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int
):
    """Log conversation metrics for analytics"""
    # In production, this would log to analytics service
    import logging
    logger = logging.getLogger(__name__)
    logger.info(
        f"Conversation metrics: conversation_id={conversation_id}, "
        f"user_id={user_id}, model={model}, "
        f"prompt_tokens={prompt_tokens}, completion_tokens={completion_tokens}"
    )
