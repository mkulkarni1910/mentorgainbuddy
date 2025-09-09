"""Document management endpoints for organizational documents"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, validator
from typing import List, Optional
import uuid
import os
from pathlib import Path
import mimetypes
import asyncio
from io import BytesIO

from core.config import get_settings
from core.database import get_db
from models.database import Document, User, Organization, DocumentType, UserRole
from api.v1.auth import get_current_user, require_role
from services.storage import StorageService
from services.text_extraction import TextExtractionService
from services.embeddings import EmbeddingService

settings = get_settings()
router = APIRouter()

# Pydantic models
class DocumentResponse(BaseModel):
    id: str
    title: str
    filename: str
    document_type: DocumentType
    description: Optional[str]
    tags: List[str]
    file_size: int
    mime_type: str
    is_public: bool
    allowed_roles: List[str]
    embedding_status: str
    uploaded_by: str
    created_at: str
    updated_at: Optional[str]

class DocumentUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    document_type: Optional[DocumentType] = None
    is_public: Optional[bool] = None
    allowed_roles: Optional[List[str]] = None

class DocumentSearchRequest(BaseModel):
    query: str
    document_types: Optional[List[DocumentType]] = None
    tags: Optional[List[str]] = None
    limit: int = 10

    @validator('limit')
    def validate_limit(cls, v):
        if v > 50:
            return 50
        return v

# Helper functions
def validate_file_type(file: UploadFile) -> bool:
    """Validate uploaded file type"""
    return file.content_type in settings.ALLOWED_DOCUMENT_TYPES

def validate_file_size(file: UploadFile) -> bool:
    """Validate file size (simplified check)"""
    # Note: In practice, you'd need to read chunks to get actual size
    return True  # Implement proper size checking based on your needs

def get_file_extension(filename: str) -> str:
    """Get file extension"""
    return Path(filename).suffix.lower()

# Document endpoints
@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    document_type: DocumentType = Form(...),
    description: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),  # JSON string of tags
    is_public: bool = Form(True),
    allowed_roles: Optional[str] = Form(None),  # JSON string of roles
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Upload a new document (Admin only)"""
    
    # Validate file
    if not validate_file_type(file):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type {file.content_type} not allowed. Allowed types: {settings.ALLOWED_DOCUMENT_TYPES}"
        )
    
    if not validate_file_size(file):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size exceeds maximum allowed size of {settings.MAX_DOCUMENT_SIZE_MB}MB"
        )
    
    # Parse tags and roles
    import json
    try:
        parsed_tags = json.loads(tags) if tags else []
        parsed_roles = json.loads(allowed_roles) if allowed_roles else ["mentor", "mentee", "admin"]
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON format for tags or allowed_roles"
        )
    
    try:
        # Read file content
        file_content = await file.read()
        file_size = len(file_content)
        
        # Generate unique filename
        file_extension = get_file_extension(file.filename)
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        
        # Initialize services
        storage_service = StorageService()
        text_extraction_service = TextExtractionService()
        
        # Store file
        file_path = await storage_service.store_file(
            file_content, 
            unique_filename, 
            current_user.organization_id
        )
        
        # Extract text content for embedding
        extracted_text = await text_extraction_service.extract_text(
            file_content, 
            file.content_type
        )
        
        # Create document record
        document = Document(
            organization_id=current_user.organization_id,
            uploaded_by=current_user.id,
            title=title,
            filename=file.filename,
            file_path=file_path,
            file_size=file_size,
            mime_type=file.content_type,
            document_type=document_type,
            description=description,
            tags=parsed_tags,
            content_extracted=extracted_text,
            is_public=is_public,
            allowed_roles=parsed_roles,
            embedding_status="pending"
        )
        
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # Start background task for embedding generation
        # In production, use Celery or similar
        asyncio.create_task(generate_embeddings_background(str(document.id), extracted_text))
        
        return DocumentResponse(
            id=str(document.id),
            title=document.title,
            filename=document.filename,
            document_type=document.document_type,
            description=document.description,
            tags=document.tags,
            file_size=document.file_size,
            mime_type=document.mime_type,
            is_public=document.is_public,
            allowed_roles=document.allowed_roles,
            embedding_status=document.embedding_status,
            uploaded_by=str(document.uploaded_by),
            created_at=document.created_at.isoformat(),
            updated_at=document.updated_at.isoformat() if document.updated_at else None
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error uploading document: {str(e)}"
        )

@router.get("/", response_model=List[DocumentResponse])
async def list_documents(
    document_type: Optional[DocumentType] = Query(None),
    tags: Optional[str] = Query(None),  # Comma-separated tags
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List documents accessible to current user"""
    
    # Base query
    query = db.query(Document).filter(
        Document.organization_id == current_user.organization_id,
        Document.is_active == True
    )
    
    # Apply role-based filtering
    if current_user.role != UserRole.ADMIN:
        query = query.filter(
            Document.is_public == True,
            Document.allowed_roles.contains([current_user.role.value])
        )
    
    # Apply filters
    if document_type:
        query = query.filter(Document.document_type == document_type)
    
    if tags:
        tag_list = [tag.strip() for tag in tags.split(',')]
        query = query.filter(Document.tags.op('&&')(tag_list))
    
    # Apply pagination
    documents = query.offset(offset).limit(limit).all()
    
    return [
        DocumentResponse(
            id=str(doc.id),
            title=doc.title,
            filename=doc.filename,
            document_type=doc.document_type,
            description=doc.description,
            tags=doc.tags,
            file_size=doc.file_size,
            mime_type=doc.mime_type,
            is_public=doc.is_public,
            allowed_roles=doc.allowed_roles,
            embedding_status=doc.embedding_status,
            uploaded_by=str(doc.uploaded_by),
            created_at=doc.created_at.isoformat(),
            updated_at=doc.updated_at.isoformat() if doc.updated_at else None
        ) for doc in documents
    ]

@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get document details"""
    
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.organization_id == current_user.organization_id,
        Document.is_active == True
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Check access permissions
    if (current_user.role != UserRole.ADMIN and 
        (not document.is_public or current_user.role.value not in document.allowed_roles)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return DocumentResponse(
        id=str(document.id),
        title=document.title,
        filename=document.filename,
        document_type=document.document_type,
        description=document.description,
        tags=document.tags,
        file_size=document.file_size,
        mime_type=document.mime_type,
        is_public=document.is_public,
        allowed_roles=document.allowed_roles,
        embedding_status=document.embedding_status,
        uploaded_by=str(document.uploaded_by),
        created_at=document.created_at.isoformat(),
        updated_at=document.updated_at.isoformat() if document.updated_at else None
    )

@router.get("/{document_id}/download")
async def download_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Download document file"""
    
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.organization_id == current_user.organization_id,
        Document.is_active == True
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Check access permissions
    if (current_user.role != UserRole.ADMIN and 
        (not document.is_public or current_user.role.value not in document.allowed_roles)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    try:
        storage_service = StorageService()
        file_content = await storage_service.get_file(document.file_path)
        
        return StreamingResponse(
            BytesIO(file_content),
            media_type=document.mime_type,
            headers={"Content-Disposition": f"attachment; filename={document.filename}"}
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error downloading document: {str(e)}"
        )

@router.put("/{document_id}", response_model=DocumentResponse)
async def update_document(
    document_id: str,
    update_data: DocumentUpdate,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Update document metadata (Admin only)"""
    
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.organization_id == current_user.organization_id,
        Document.is_active == True
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Update fields
    update_fields = update_data.dict(exclude_unset=True)
    for field, value in update_fields.items():
        setattr(document, field, value)
    
    db.commit()
    db.refresh(document)
    
    return DocumentResponse(
        id=str(document.id),
        title=document.title,
        filename=document.filename,
        document_type=document.document_type,
        description=document.description,
        tags=document.tags,
        file_size=document.file_size,
        mime_type=document.mime_type,
        is_public=document.is_public,
        allowed_roles=document.allowed_roles,
        embedding_status=document.embedding_status,
        uploaded_by=str(document.uploaded_by),
        created_at=document.created_at.isoformat(),
        updated_at=document.updated_at.isoformat() if document.updated_at else None
    )

@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Delete document (Admin only)"""
    
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.organization_id == current_user.organization_id,
        Document.is_active == True
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Soft delete
    document.is_active = False
    db.commit()
    
    # Clean up storage in background
    asyncio.create_task(cleanup_document_storage(document.file_path))
    
    return {"message": "Document deleted successfully"}

@router.post("/search")
async def search_documents(
    search_request: DocumentSearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Search documents using text similarity"""
    
    try:
        embedding_service = EmbeddingService()
        results = await embedding_service.search_documents(
            query=search_request.query,
            organization_id=current_user.organization_id,
            user_role=current_user.role,
            document_types=search_request.document_types,
            tags=search_request.tags,
            limit=search_request.limit
        )
        
        return results
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error searching documents: {str(e)}"
        )

# Background tasks
async def generate_embeddings_background(document_id: str, text_content: str):
    """Generate embeddings for document in background"""
    try:
        embedding_service = EmbeddingService()
        await embedding_service.generate_document_embedding(document_id, text_content)
    except Exception as e:
        # Log error in production
        print(f"Error generating embeddings for document {document_id}: {e}")

async def cleanup_document_storage(file_path: str):
    """Clean up document storage in background"""
    try:
        storage_service = StorageService()
        await storage_service.delete_file(file_path)
    except Exception as e:
        # Log error in production
        print(f"Error cleaning up storage for {file_path}: {e}")
