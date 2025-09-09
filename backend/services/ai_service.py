"""
AI service for generating conversational responses

Integrates with various AI providers (OpenAI, Anthropic, Cohere) to generate
contextual responses for mentor-mentee interactions with document retrieval.
"""

import asyncio
from typing import List, Dict, Any, Optional, Tuple
import json
import logging
from dataclasses import dataclass

# AI provider imports
try:
    import openai
except ImportError:
    openai = None

try:
    import anthropic
except ImportError:
    anthropic = None

try:
    import cohere
except ImportError:
    cohere = None

from core.config import get_settings
from services.embeddings import EmbeddingService
from services.mentor_recommender import MentorRecommender

settings = get_settings()
logger = logging.getLogger(__name__)

@dataclass
class AIResponse:
    response: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    confidence_score: float
    referenced_documents: List[Dict[str, Any]]
    referenced_profiles: List[Dict[str, Any]]

class AIService:
    """Service for generating AI responses with context"""
    
    def __init__(self):
        self.settings = settings
        self.embedding_service = EmbeddingService()
        self.mentor_recommender = MentorRecommender()
        self._initialize_providers()
    
    def _initialize_providers(self):
        """Initialize AI providers based on configuration"""
        self.providers = {}
        
        # Initialize OpenAI
        if settings.OPENAI_API_KEY and openai:
            openai.api_key = settings.OPENAI_API_KEY
            self.providers['openai'] = True
            logger.info("OpenAI provider initialized")
        
        # Initialize Anthropic
        if settings.ANTHROPIC_API_KEY and anthropic:
            self.anthropic_client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
            self.providers['anthropic'] = True
            logger.info("Anthropic provider initialized")
        
        # Initialize Cohere
        if settings.COHERE_API_KEY and cohere:
            self.cohere_client = cohere.Client(settings.COHERE_API_KEY)
            self.providers['cohere'] = True
            logger.info("Cohere provider initialized")
        
        if not self.providers:
            raise Exception("No AI providers available. Configure at least one AI service.")
    
    async def generate_response(
        self,
        user_message: str,
        conversation_history: List[str],
        user_context: Dict[str, Any],
        context_type: str = "general",
        context_metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate AI response with context and document retrieval"""
        
        try:
            # Search for relevant documents
            relevant_documents = await self._search_relevant_documents(
                user_message,
                user_context["organization_id"],
                user_context["role"],
                context_type
            )
            
            # Get mentor recommendations if applicable
            mentor_profiles = await self._get_mentor_recommendations(
                user_message,
                user_context,
                context_type
            )
            
            # Build conversation context
            system_prompt = self._build_system_prompt(
                user_context,
                context_type,
                relevant_documents,
                mentor_profiles
            )
            
            # Generate response using primary provider
            response = await self._generate_with_primary_provider(
                system_prompt,
                conversation_history,
                user_message,
                user_context
            )
            
            return {
                "response": response["content"],
                "model": response["model"],
                "prompt_tokens": response.get("prompt_tokens", 0),
                "completion_tokens": response.get("completion_tokens", 0),
                "confidence_score": response.get("confidence_score", 0.8),
                "referenced_documents": [
                    {
                        "id": doc.document_id,
                        "title": doc.title,
                        "snippet": doc.content_snippet,
                        "similarity_score": doc.similarity_score
                    } for doc in relevant_documents[:3]  # Top 3 documents
                ],
                "referenced_profiles": mentor_profiles
            }
            
        except Exception as e:
            logger.error(f"Error generating AI response: {e}")
            
            # Return fallback response
            return {
                "response": "I apologize, but I'm having trouble processing your request right now. Could you please rephrase your question or try again in a moment?",
                "model": "fallback",
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "confidence_score": 0.0,
                "referenced_documents": [],
                "referenced_profiles": []
            }
    
    async def _search_relevant_documents(
        self,
        query: str,
        organization_id: str,
        user_role: str,
        context_type: str
    ) -> List[Any]:
        """Search for documents relevant to the user's query"""
        
        try:
            # Enhance query based on context type
            enhanced_query = self._enhance_query_for_context(query, context_type)
            
            # Search documents
            from models.database import UserRole
            role_enum = UserRole(user_role)
            
            results = await self.embedding_service.search_documents(
                query=enhanced_query,
                organization_id=organization_id,
                user_role=role_enum,
                limit=5
            )
            
            return results
            
        except Exception as e:
            logger.error(f"Error searching documents: {e}")
            return []
    
    async def _get_mentor_recommendations(
        self,
        query: str,
        user_context: Dict[str, Any],
        context_type: str
    ) -> List[Dict[str, Any]]:
        """Get mentor recommendations if the query is about finding mentors"""
        
        if context_type in ["mentor_search", "career_guidance"] or any(
            keyword in query.lower() 
            for keyword in ["mentor", "guidance", "advice", "career", "professional"]
        ):
            try:
                recommendations = await self.mentor_recommender.find_mentors(
                    user_id=user_context["user_id"],
                    query=query,
                    preferences=user_context.get("preferences", {}),
                    limit=3
                )
                
                return [
                    {
                        "id": mentor["id"],
                        "name": mentor["name"],
                        "title": mentor.get("designation"),
                        "department": mentor.get("department"),
                        "expertise": mentor.get("expertise", []),
                        "match_score": mentor.get("match_score", 0.0)
                    } for mentor in recommendations
                ]
                
            except Exception as e:
                logger.error(f"Error getting mentor recommendations: {e}")
        
        return []
    
    def _build_system_prompt(
        self,
        user_context: Dict[str, Any],
        context_type: str,
        documents: List[Any],
        mentors: List[Dict[str, Any]]
    ) -> str:
        """Build system prompt with context"""
        
        base_prompt = f"""You are an AI buddy for a mentor-mentee platform. You help users by providing contextual guidance and support.

User Context:
- Name: {user_context.get('name', 'User')}
- Role: {user_context.get('role', 'Unknown')}
- Department: {user_context.get('department', 'Unknown')}
- Organization ID: {user_context.get('organization_id')}

Your role is to:
1. Provide helpful, accurate, and contextual responses
2. Use organizational documents to inform your answers
3. Suggest relevant mentors when appropriate
4. Be supportive and professional in tone
5. Encourage learning and growth

Guidelines:
- Keep responses concise but informative
- Reference specific documents when relevant
- Suggest concrete next steps when possible
- Be encouraging and supportive
- Ask clarifying questions when needed"""
        
        # Add document context
        if documents:
            base_prompt += "\n\nRelevant Documents:\n"
            for i, doc in enumerate(documents[:3], 1):
                base_prompt += f"{i}. {doc.title}: {doc.content_snippet}\n"
        
        # Add mentor recommendations
        if mentors:
            base_prompt += "\n\nRelevant Mentors:\n"
            for i, mentor in enumerate(mentors, 1):
                base_prompt += f"{i}. {mentor['name']} - {mentor.get('title', 'N/A')} in {mentor.get('department', 'N/A')}\n"
        
        # Add context-specific instructions
        if context_type == "career_guidance":
            base_prompt += "\n\nFocus on career development, skill building, and professional growth advice."
        elif context_type == "hr_query":
            base_prompt += "\n\nFocus on HR policies, procedures, and workplace guidelines."
        elif context_type == "learning":
            base_prompt += "\n\nFocus on learning resources, training opportunities, and skill development."
        elif context_type == "mentor_search":
            base_prompt += "\n\nHelp the user find suitable mentors and provide guidance on mentoring relationships."
        
        return base_prompt
    
    def _enhance_query_for_context(self, query: str, context_type: str) -> str:
        """Enhance query based on context type for better document retrieval"""
        
        enhancements = {
            "hr_query": "HR policy procedure guideline",
            "career_guidance": "career development professional growth",
            "learning": "training learning development skill",
            "mentor_search": "mentoring guidance expertise",
            "onboarding": "onboarding new employee welcome"
        }
        
        enhancement = enhancements.get(context_type, "")
        if enhancement:
            return f"{query} {enhancement}"
        
        return query
    
    async def _generate_with_primary_provider(
        self,
        system_prompt: str,
        conversation_history: List[str],
        user_message: str,
        user_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate response using the primary AI provider"""
        
        primary_provider = settings.PRIMARY_AI_PROVIDER
        
        # Try primary provider first
        if primary_provider in self.providers:
            try:
                if primary_provider == "openai":
                    return await self._generate_openai_response(
                        system_prompt, conversation_history, user_message
                    )
                elif primary_provider == "anthropic":
                    return await self._generate_anthropic_response(
                        system_prompt, conversation_history, user_message
                    )
                elif primary_provider == "cohere":
                    return await self._generate_cohere_response(
                        system_prompt, conversation_history, user_message
                    )
            except Exception as e:
                logger.error(f"Primary provider {primary_provider} failed: {e}")
        
        # Try fallback providers
        for fallback_provider in settings.FALLBACK_AI_PROVIDERS:
            if fallback_provider in self.providers and fallback_provider != primary_provider:
                try:
                    if fallback_provider == "openai":
                        return await self._generate_openai_response(
                            system_prompt, conversation_history, user_message
                        )
                    elif fallback_provider == "anthropic":
                        return await self._generate_anthropic_response(
                            system_prompt, conversation_history, user_message
                        )
                    elif fallback_provider == "cohere":
                        return await self._generate_cohere_response(
                            system_prompt, conversation_history, user_message
                        )
                except Exception as e:
                    logger.error(f"Fallback provider {fallback_provider} failed: {e}")
                    continue
        
        raise Exception("All AI providers failed")
    
    async def _generate_openai_response(
        self,
        system_prompt: str,
        conversation_history: List[str],
        user_message: str
    ) -> Dict[str, Any]:
        """Generate response using OpenAI"""
        
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history
        for i, msg in enumerate(conversation_history):
            role = "user" if i % 2 == 0 else "assistant"
            messages.append({"role": role, "content": msg})
        
        # Add current user message
        messages.append({"role": "user", "content": user_message})
        
        response = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: openai.ChatCompletion.create(
                model=settings.OPENAI_MODEL,
                messages=messages,
                max_tokens=settings.OPENAI_MAX_TOKENS,
                temperature=settings.OPENAI_TEMPERATURE
            )
        )
        
        return {
            "content": response.choices[0].message.content,
            "model": settings.OPENAI_MODEL,
            "prompt_tokens": response.usage.prompt_tokens,
            "completion_tokens": response.usage.completion_tokens,
            "confidence_score": 0.9  # OpenAI doesn't provide confidence scores
        }
    
    async def _generate_anthropic_response(
        self,
        system_prompt: str,
        conversation_history: List[str],
        user_message: str
    ) -> Dict[str, Any]:
        """Generate response using Anthropic Claude"""
        
        # Build conversation for Claude
        conversation = ""
        for i, msg in enumerate(conversation_history):
            if i % 2 == 0:
                conversation += f"\n\nHuman: {msg}"
            else:
                conversation += f"\n\nAssistant: {msg}"
        
        conversation += f"\n\nHuman: {user_message}\n\nAssistant:"
        
        prompt = f"{system_prompt}\n\n{conversation}"
        
        response = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: self.anthropic_client.completions.create(
                model=settings.ANTHROPIC_MODEL,
                prompt=prompt,
                max_tokens_to_sample=2000,
            )
        )
        
        return {
            "content": response.completion.strip(),
            "model": settings.ANTHROPIC_MODEL,
            "prompt_tokens": 0,  # Anthropic doesn't provide token counts in the same way
            "completion_tokens": 0,
            "confidence_score": 0.85
        }
    
    async def _generate_cohere_response(
        self,
        system_prompt: str,
        conversation_history: List[str],
        user_message: str
    ) -> Dict[str, Any]:
        """Generate response using Cohere"""
        
        # Build conversation context
        conversation_context = f"{system_prompt}\n\nConversation History:\n"
        for i, msg in enumerate(conversation_history):
            speaker = "User" if i % 2 == 0 else "Assistant"
            conversation_context += f"{speaker}: {msg}\n"
        
        prompt = f"{conversation_context}\nUser: {user_message}\nAssistant:"
        
        response = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: self.cohere_client.generate(
                model=settings.COHERE_MODEL,
                prompt=prompt,
                max_tokens=2000,
                temperature=0.7
            )
        )
        
        return {
            "content": response.generations[0].text.strip(),
            "model": settings.COHERE_MODEL,
            "prompt_tokens": 0,  # Cohere API structure differs
            "completion_tokens": 0,
            "confidence_score": 0.8
        }
    
    async def generate_conversation_title(
        self,
        user_message: str,
        ai_response: str
    ) -> str:
        """Generate a title for the conversation"""
        
        try:
            prompt = f"Generate a concise title (max 50 characters) for this conversation:\n\nUser: {user_message}\nAssistant: {ai_response}\n\nTitle:"
            
            if "openai" in self.providers:
                response = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: openai.ChatCompletion.create(
                        model="gpt-3.5-turbo",
                        messages=[{"role": "user", "content": prompt}],
                        max_tokens=20,
                        temperature=0.3
                    )
                )
                title = response.choices[0].message.content.strip()
                return title if len(title) <= 50 else title[:47] + "..."
        
        except Exception:
            pass
        
        # Fallback: use first few words of user message
        words = user_message.split()[:5]
        return " ".join(words) + ("..." if len(user_message.split()) > 5 else "")
    
    def get_provider_status(self) -> Dict[str, Any]:
        """Get status of AI providers"""
        
        return {
            "primary_provider": settings.PRIMARY_AI_PROVIDER,
            "available_providers": list(self.providers.keys()),
            "fallback_providers": settings.FALLBACK_AI_PROVIDERS,
            "configuration": {
                "openai_configured": bool(settings.OPENAI_API_KEY),
                "anthropic_configured": bool(settings.ANTHROPIC_API_KEY),
                "cohere_configured": bool(settings.COHERE_API_KEY)
            }
        }
