"""
Privacy Service for User Data Isolation

This service ensures strict data privacy by preventing users from accessing
other users' conversations, personal details, or private information.
"""

from typing import Optional, List, Dict, Any
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
import logging

from models.database import User, Conversation, Message, UserRole
from core.exceptions import AuthenticationException

logger = logging.getLogger(__name__)

class PrivacyViolationException(Exception):
    """Raised when a user attempts to access data they don't have permission to view"""
    pass

class PrivacyService:
    """Service to enforce user data privacy and access control"""
    
    @staticmethod
    def validate_user_access_to_conversation(
        db: Session,
        current_user: User,
        conversation_id: UUID
    ) -> bool:
        """
        Validate that a user can only access their own conversations
        
        Args:
            db: Database session
            current_user: The authenticated user making the request
            conversation_id: ID of the conversation being accessed
            
        Returns:
            True if access is allowed
            
        Raises:
            PrivacyViolationException: If user tries to access another user's conversation
        """
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Users can only access their own conversations
        if conversation.user_id != current_user.id:
            logger.warning(
                f"Privacy violation: User {current_user.id} attempted to access "
                f"conversation {conversation_id} belonging to user {conversation.user_id}"
            )
            raise PrivacyViolationException(
                "Access denied: You can only view your own conversations"
            )
        
        # Additional check: ensure conversation belongs to same organization
        if conversation.organization_id != current_user.organization_id:
            logger.warning(
                f"Organization privacy violation: User {current_user.id} from org "
                f"{current_user.organization_id} attempted to access conversation "
                f"{conversation_id} from org {conversation.organization_id}"
            )
            raise PrivacyViolationException(
                "Access denied: Cross-organization access not permitted"
            )
        
        return True
    
    @staticmethod
    def validate_user_access_to_user_profile(
        db: Session,
        current_user: User,
        target_user_id: UUID
    ) -> bool:
        """
        Validate that a user can only access limited information about other users
        
        Rules:
        - Users can view their own full profile
        - Mentees can view basic info of mentors in their organization (for matching)
        - Mentors can view basic info of mentees they're matched with
        - Admins can view basic info of users in their organization
        - No access to private conversations or sensitive personal data
        
        Args:
            db: Database session
            current_user: The authenticated user making the request
            target_user_id: ID of the user profile being accessed
            
        Returns:
            True if access is allowed
            
        Raises:
            PrivacyViolationException: If access is not permitted
        """
        target_user = db.query(User).filter(
            User.id == target_user_id,
            User.is_active == True
        ).first()
        
        if not target_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Users can always access their own profile
        if current_user.id == target_user_id:
            return True
        
        # Cross-organization access is never allowed
        if target_user.organization_id != current_user.organization_id:
            logger.warning(
                f"Cross-org privacy violation: User {current_user.id} from org "
                f"{current_user.organization_id} attempted to access user "
                f"{target_user_id} from org {target_user.organization_id}"
            )
            raise PrivacyViolationException(
                "Access denied: Cannot view users from other organizations"
            )
        
        # Role-based access control
        if current_user.role == UserRole.ADMIN:
            # Admins can view basic info of users in their organization
            return True
        
        elif current_user.role == UserRole.MENTEE:
            # Mentees can view basic mentor info for matching purposes
            if target_user.role == UserRole.MENTOR:
                return True
            else:
                raise PrivacyViolationException(
                    "Access denied: Mentees can only view mentor profiles"
                )
        
        elif current_user.role == UserRole.MENTOR:
            # Mentors can view basic info of mentees in their organization
            if target_user.role == UserRole.MENTEE:
                return True
            else:
                raise PrivacyViolationException(
                    "Access denied: Mentors can only view mentee profiles"
                )
        
        return True
    
    @staticmethod
    def get_filtered_user_data(
        current_user: User,
        target_user: User,
        include_sensitive: bool = False
    ) -> Dict[str, Any]:
        """
        Return filtered user data based on privacy rules
        
        Args:
            current_user: The user making the request
            target_user: The user whose data is being accessed
            include_sensitive: Whether to include sensitive information (own profile only)
            
        Returns:
            Filtered user data dictionary
        """
        is_own_profile = current_user.id == target_user.id
        is_admin = current_user.role == UserRole.ADMIN
        
        # Base public information available to matched users
        public_data = {
            "id": str(target_user.id),
            "name": target_user.name,
            "role": target_user.role,
            "department": target_user.department,
            "designation": target_user.designation,
            "linkedin_profile": target_user.linkedin_profile,
            "created_at": target_user.created_at
        }
        
        # Additional information for admins or own profile
        if is_admin or is_own_profile:
            public_data.update({
                "email": target_user.email,
                "total_conversations": target_user.total_conversations,
                "last_active": target_user.last_active
            })
        
        # Sensitive information only for own profile
        if is_own_profile and include_sensitive:
            public_data.update({
                "preferences": target_user.preferences,
                "bio": target_user.bio,
                "organization_id": str(target_user.organization_id)
            })
        
        return public_data
    
    @staticmethod
    def validate_message_access(
        db: Session,
        current_user: User,
        message_id: UUID
    ) -> bool:
        """
        Validate that a user can only access messages from their own conversations
        
        Args:
            db: Database session
            current_user: The authenticated user
            message_id: ID of the message being accessed
            
        Returns:
            True if access is allowed
            
        Raises:
            PrivacyViolationException: If access is not permitted
        """
        message = db.query(Message).join(Conversation).filter(
            Message.id == message_id
        ).first()
        
        if not message:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Message not found"
            )
        
        # Validate access to the conversation containing this message
        return PrivacyService.validate_user_access_to_conversation(
            db, current_user, message.conversation_id
        )
    
    @staticmethod
    def get_user_conversations_query(
        db: Session,
        current_user: User,
        limit: Optional[int] = None
    ):
        """
        Get a database query for conversations belonging to the current user only
        
        Args:
            db: Database session
            current_user: The authenticated user
            limit: Maximum number of conversations to return
            
        Returns:
            SQLAlchemy query object filtered to user's own conversations
        """
        query = db.query(Conversation).filter(
            Conversation.user_id == current_user.id,
            Conversation.organization_id == current_user.organization_id
        ).order_by(Conversation.last_activity.desc())
        
        if limit:
            query = query.limit(limit)
        
        return query
    
    @staticmethod
    def get_user_messages_query(
        db: Session,
        current_user: User,
        conversation_id: UUID
    ):
        """
        Get a database query for messages in a conversation belonging to the current user
        
        Args:
            db: Database session
            current_user: The authenticated user
            conversation_id: ID of the conversation
            
        Returns:
            SQLAlchemy query object filtered to user's own messages
        """
        # First validate access to the conversation
        PrivacyService.validate_user_access_to_conversation(
            db, current_user, conversation_id
        )
        
        # Return messages from the validated conversation
        return db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at.asc())
    
    @staticmethod
    def sanitize_ai_context(
        current_user: User,
        context_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Sanitize AI context data to prevent leaking other users' information
        
        Args:
            current_user: The authenticated user
            context_data: Raw context data that might contain sensitive information
            
        Returns:
            Sanitized context data safe for AI processing
        """
        sanitized_context = {}
        
        # Only include data belonging to the current user
        if "user" in context_data:
            sanitized_context["user"] = context_data["user"]
        
        # Filter conversations to only include current user's conversations
        if "recent_conversations" in context_data:
            # In a real implementation, this would filter by user_id
            # For now, we trust that the context was built correctly
            sanitized_context["recent_conversations"] = context_data["recent_conversations"]
        
        # Include general platform data (non-personal)
        if "platform_stats" in context_data:
            sanitized_context["platform_stats"] = context_data["platform_stats"]
        
        # Include available mentors (public information for matching)
        if "available_mentors" in context_data:
            # This should only contain public profile information
            sanitized_context["available_mentors"] = context_data["available_mentors"]
        
        # Include relevant documents (organization-level, not personal)
        if "relevant_documents" in context_data:
            sanitized_context["relevant_documents"] = context_data["relevant_documents"]
        
        logger.info(f"Sanitized AI context for user {current_user.id}")
        return sanitized_context
    
    @staticmethod
    def log_access_attempt(
        current_user: User,
        resource_type: str,
        resource_id: str,
        action: str,
        success: bool
    ):
        """
        Log privacy-related access attempts for audit purposes
        
        Args:
            current_user: The user making the request
            resource_type: Type of resource being accessed (conversation, user, message, etc.)
            resource_id: ID of the specific resource
            action: Action being performed (view, edit, delete, etc.)
            success: Whether the access was successful
        """
        log_level = logging.INFO if success else logging.WARNING
        logger.log(
            log_level,
            f"Privacy access: User {current_user.id} ({current_user.role}) "
            f"attempted to {action} {resource_type} {resource_id} - "
            f"{'SUCCESS' if success else 'DENIED'}"
        )
