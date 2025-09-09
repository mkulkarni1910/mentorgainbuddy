"""
Embeddings service for document search and similarity matching

Handles vector embeddings generation, storage, and similarity search
for document retrieval in AI conversations.
"""

import asyncio
from typing import List, Dict, Any, Optional, Tuple
import json
import numpy as np
from dataclasses import dataclass
import logging

# Vector database imports
try:
    import pinecone
except ImportError:
    pinecone = None

try:
    import chromadb
    from chromadb.config import Settings
except ImportError:
    chromadb = None

# AI service imports for embeddings
try:
    import openai
except ImportError:
    openai = None

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None

from sqlalchemy.orm import Session
from core.config import get_settings
from core.database import get_db
from models.database import Document, UserRole

settings = get_settings()
logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    document_id: str
    title: str
    content_snippet: str
    similarity_score: float
    document_type: str
    tags: List[str]

class EmbeddingService:
    """Service for handling document embeddings and similarity search"""
    
    def __init__(self):
        self.settings = settings
        self.embedding_model = None
        self.vector_client = None
        self._initialize_services()
    
    def _initialize_services(self):
        """Initialize embedding models and vector database clients"""
        
        # Initialize embedding service
        if settings.PRIMARY_AI_PROVIDER == "openai" and settings.OPENAI_API_KEY:
            # Use OpenAI embeddings
            if openai:
                openai.api_key = settings.OPENAI_API_KEY
                self.embedding_provider = "openai"
            else:
                logger.warning("OpenAI not available, falling back to sentence-transformers")
                self._init_sentence_transformers()
        else:
            self._init_sentence_transformers()
        
        # Initialize vector database
        if settings.PINECONE_API_KEY and pinecone:
            # Use Pinecone for production
            pinecone.init(
                api_key=settings.PINECONE_API_KEY,
                environment=settings.PINECONE_ENVIRONMENT
            )
            try:
                self.vector_client = pinecone.Index(settings.PINECONE_INDEX_NAME)
                self.vector_db_type = "pinecone"
                logger.info("Initialized Pinecone vector database")
            except Exception as e:
                logger.warning(f"Failed to initialize Pinecone: {e}")
                self._init_chroma()
        else:
            self._init_chroma()
    
    def _init_sentence_transformers(self):
        """Initialize sentence transformers as fallback"""
        if SentenceTransformer:
            try:
                self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
                self.embedding_provider = "sentence_transformers"
                logger.info("Initialized sentence-transformers embedding model")
            except Exception as e:
                logger.error(f"Failed to initialize sentence-transformers: {e}")
                raise Exception("No embedding service available")
        else:
            raise Exception("No embedding service available - install sentence-transformers or configure OpenAI")
    
    def _init_chroma(self):
        """Initialize ChromaDB as fallback vector database"""
        if chromadb:
            try:
                self.vector_client = chromadb.Client(
                    Settings(
                        chroma_db_impl="duckdb+parquet",
                        persist_directory=settings.CHROMA_PERSIST_DIRECTORY
                    )
                )
                self.vector_db_type = "chroma"
                
                # Get or create collection
                collection_name = f"documents_{settings.ENVIRONMENT}"
                try:
                    self.document_collection = self.vector_client.get_collection(collection_name)
                except:
                    self.document_collection = self.vector_client.create_collection(collection_name)
                
                logger.info("Initialized ChromaDB vector database")
            except Exception as e:
                logger.error(f"Failed to initialize ChromaDB: {e}")
                raise Exception("No vector database available")
        else:
            raise Exception("No vector database available - install chromadb or configure Pinecone")
    
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding vector for given text"""
        
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")
        
        try:
            if self.embedding_provider == "openai":
                # Use OpenAI embeddings
                response = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: openai.Embedding.create(
                        model="text-embedding-ada-002",
                        input=text[:8000]  # OpenAI limit
                    )
                )
                return response['data'][0]['embedding']
                
            elif self.embedding_provider == "sentence_transformers":
                # Use sentence transformers
                embedding = await asyncio.get_event_loop().run_in_executor(
                    None,
                    self.embedding_model.encode,
                    text
                )
                return embedding.tolist()
            
        except Exception as e:
            raise Exception(f"Failed to generate embedding: {str(e)}")
    
    async def generate_document_embedding(self, document_id: str, text_content: str):
        """Generate and store embedding for a document"""
        
        try:
            # Generate embedding
            embedding = await self.generate_embedding(text_content)
            
            # Prepare metadata
            metadata = {
                "document_id": document_id,
                "content_preview": text_content[:500],
                "text_length": len(text_content),
                "embedding_model": self.embedding_provider
            }
            
            # Store in vector database
            if self.vector_db_type == "pinecone":
                # Store in Pinecone
                self.vector_client.upsert([
                    (document_id, embedding, metadata)
                ])
                
            elif self.vector_db_type == "chroma":
                # Store in ChromaDB
                self.document_collection.upsert(
                    ids=[document_id],
                    embeddings=[embedding],
                    metadatas=[metadata],
                    documents=[text_content[:1000]]  # ChromaDB document limit
                )
            
            # Update document status in database
            from core.database import SessionLocal
            with SessionLocal() as db:
                document = db.query(Document).filter(Document.id == document_id).first()
                if document:
                    document.embedding_status = "completed"
                    document.embedding_vector_id = document_id
                    db.commit()
            
            logger.info(f"Generated embedding for document {document_id}")
            
        except Exception as e:
            # Update document status to failed
            try:
                from core.database import SessionLocal
                with SessionLocal() as db:
                    document = db.query(Document).filter(Document.id == document_id).first()
                    if document:
                        document.embedding_status = "failed"
                        db.commit()
            except:
                pass
            
            logger.error(f"Failed to generate embedding for document {document_id}: {e}")
            raise
    
    async def search_documents(
        self,
        query: str,
        organization_id: str,
        user_role: UserRole,
        document_types: Optional[List[str]] = None,
        tags: Optional[List[str]] = None,
        limit: int = 10
    ) -> List[SearchResult]:
        """Search documents using similarity matching"""
        
        try:
            # Generate query embedding
            query_embedding = await self.generate_embedding(query)
            
            # Perform similarity search
            if self.vector_db_type == "pinecone":
                results = self._search_pinecone(query_embedding, limit * 2)  # Get more for filtering
            elif self.vector_db_type == "chroma":
                results = self._search_chroma(query_embedding, limit * 2)
            else:
                raise Exception("No vector database available")
            
            # Filter results based on permissions and criteria
            filtered_results = await self._filter_search_results(
                results,
                organization_id,
                user_role,
                document_types,
                tags,
                limit
            )
            
            return filtered_results
            
        except Exception as e:
            logger.error(f"Document search failed: {e}")
            raise Exception(f"Search failed: {str(e)}")
    
    def _search_pinecone(self, query_embedding: List[float], limit: int) -> List[Dict]:
        """Search using Pinecone"""
        
        try:
            response = self.vector_client.query(
                vector=query_embedding,
                top_k=limit,
                include_metadata=True
            )
            
            return [
                {
                    'id': match['id'],
                    'score': match['score'],
                    'metadata': match['metadata']
                }
                for match in response['matches']
            ]
            
        except Exception as e:
            raise Exception(f"Pinecone search failed: {str(e)}")
    
    def _search_chroma(self, query_embedding: List[float], limit: int) -> List[Dict]:
        """Search using ChromaDB"""
        
        try:
            results = self.document_collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                include=['metadatas', 'documents', 'distances']
            )
            
            search_results = []
            for i in range(len(results['ids'][0])):
                search_results.append({
                    'id': results['ids'][0][i],
                    'score': 1.0 - results['distances'][0][i],  # Convert distance to similarity
                    'metadata': results['metadatas'][0][i],
                    'document': results['documents'][0][i]
                })
            
            return search_results
            
        except Exception as e:
            raise Exception(f"ChromaDB search failed: {str(e)}")
    
    async def _filter_search_results(
        self,
        raw_results: List[Dict],
        organization_id: str,
        user_role: UserRole,
        document_types: Optional[List[str]],
        tags: Optional[List[str]],
        limit: int
    ) -> List[SearchResult]:
        """Filter search results based on permissions and criteria"""
        
        # Get document IDs from results
        document_ids = [result['id'] for result in raw_results]
        
        # Query database for document details and permissions
        from core.database import SessionLocal
        with SessionLocal() as db:
            query = db.query(Document).filter(
                Document.id.in_(document_ids),
                Document.organization_id == organization_id,
                Document.is_active == True
            )
            
            # Apply role-based filtering
            if user_role != UserRole.ADMIN:
                query = query.filter(
                    Document.is_public == True,
                    Document.allowed_roles.contains([user_role.value])
                )
            
            # Apply document type filter
            if document_types:
                query = query.filter(Document.document_type.in_(document_types))
            
            # Apply tags filter
            if tags:
                query = query.filter(Document.tags.op('&&')(tags))
            
            documents = {str(doc.id): doc for doc in query.all()}
        
        # Build filtered results
        filtered_results = []
        for result in raw_results:
            document_id = result['id']
            if document_id in documents:
                doc = documents[document_id]
                
                # Get content snippet
                content_snippet = self._get_content_snippet(
                    result.get('document', doc.content_extracted or ''),
                    result.get('metadata', {}).get('content_preview', '')
                )
                
                filtered_results.append(SearchResult(
                    document_id=document_id,
                    title=doc.title,
                    content_snippet=content_snippet,
                    similarity_score=result['score'],
                    document_type=doc.document_type.value,
                    tags=doc.tags or []
                ))
                
                if len(filtered_results) >= limit:
                    break
        
        return filtered_results
    
    def _get_content_snippet(self, full_content: str, preview: str, max_length: int = 200) -> str:
        """Extract a relevant content snippet"""
        
        content = preview or full_content or ""
        if len(content) <= max_length:
            return content
        
        # Try to find a sentence boundary near the limit
        truncated = content[:max_length]
        last_sentence = truncated.rfind('.')
        
        if last_sentence > max_length // 2:
            return truncated[:last_sentence + 1]
        else:
            # Fall back to word boundary
            last_space = truncated.rfind(' ')
            if last_space > max_length // 2:
                return truncated[:last_space] + '...'
            else:
                return truncated + '...'
    
    async def delete_document_embedding(self, document_id: str):
        """Delete document embedding from vector database"""
        
        try:
            if self.vector_db_type == "pinecone":
                self.vector_client.delete(ids=[document_id])
            elif self.vector_db_type == "chroma":
                self.document_collection.delete(ids=[document_id])
            
            logger.info(f"Deleted embedding for document {document_id}")
            
        except Exception as e:
            logger.error(f"Failed to delete embedding for document {document_id}: {e}")
    
    async def get_similar_documents(self, document_id: str, limit: int = 5) -> List[SearchResult]:
        """Find similar documents to a given document"""
        
        try:
            # Get the document's embedding or content
            from core.database import SessionLocal
            with SessionLocal() as db:
                document = db.query(Document).filter(Document.id == document_id).first()
                if not document or not document.content_extracted:
                    return []
                
                # Use the document's content to find similar documents
                return await self.search_documents(
                    query=document.content_extracted[:1000],  # Use first 1000 chars as query
                    organization_id=str(document.organization_id),
                    user_role=UserRole.ADMIN,  # Admin can see all documents
                    limit=limit + 1  # Get one extra to exclude the original document
                )
            
        except Exception as e:
            logger.error(f"Failed to find similar documents for {document_id}: {e}")
            return []
    
    def get_embedding_stats(self) -> Dict[str, Any]:
        """Get statistics about embeddings"""
        
        stats = {
            "embedding_provider": self.embedding_provider,
            "vector_db_type": self.vector_db_type,
            "total_documents": 0,
            "pending_embeddings": 0,
            "failed_embeddings": 0
        }
        
        try:
            from core.database import SessionLocal
            with SessionLocal() as db:
                stats["total_documents"] = db.query(Document).filter(Document.is_active == True).count()
                stats["pending_embeddings"] = db.query(Document).filter(
                    Document.is_active == True,
                    Document.embedding_status == "pending"
                ).count()
                stats["failed_embeddings"] = db.query(Document).filter(
                    Document.is_active == True,
                    Document.embedding_status == "failed"
                ).count()
                
        except Exception as e:
            logger.error(f"Failed to get embedding stats: {e}")
        
        return stats
