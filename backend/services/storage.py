"""
Storage service for handling file uploads and retrieval with MinIO/S3

This service provides a unified interface for storing and retrieving documents
in object storage (MinIO for local development, S3 for production).
"""

import asyncio
from typing import Optional, List
import aiofiles
from minio import Minio
from minio.error import S3Error
import boto3
from botocore.exceptions import ClientError
from io import BytesIO
import os
from pathlib import Path

from core.config import get_settings

settings = get_settings()

class StorageService:
    """Service for handling file storage operations"""
    
    def __init__(self):
        self.settings = settings
        if settings.is_development:
            # Use MinIO for local development
            self.client = Minio(
                settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_USE_SSL
            )
            self.bucket_name = settings.MINIO_BUCKET_NAME
        else:
            # Use S3 for production
            self.client = boto3.client('s3')
            self.bucket_name = settings.S3_BUCKET_NAME if hasattr(settings, 'S3_BUCKET_NAME') else settings.MINIO_BUCKET_NAME
        
        self._ensure_bucket_exists()
    
    def _ensure_bucket_exists(self):
        """Ensure the storage bucket exists"""
        try:
            if settings.is_development:
                # MinIO
                if not self.client.bucket_exists(self.bucket_name):
                    self.client.make_bucket(self.bucket_name)
            else:
                # S3
                self.client.head_bucket(Bucket=self.bucket_name)
        except (S3Error, ClientError) as e:
            if settings.is_development:
                # Try to create bucket for MinIO
                try:
                    self.client.make_bucket(self.bucket_name)
                except S3Error:
                    pass  # Bucket might already exist
            else:
                # Log error for S3
                print(f"S3 bucket {self.bucket_name} not accessible: {e}")
    
    async def store_file(self, file_content: bytes, filename: str, organization_id: str) -> str:
        """Store file content in object storage"""
        
        # Create organization-specific path
        object_path = f"organizations/{organization_id}/documents/{filename}"
        
        try:
            if settings.is_development:
                # MinIO
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    self.client.put_object,
                    self.bucket_name,
                    object_path,
                    BytesIO(file_content),
                    len(file_content)
                )
            else:
                # S3
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    self.client.put_object,
                    **{
                        'Bucket': self.bucket_name,
                        'Key': object_path,
                        'Body': file_content
                    }
                )
            
            return object_path
            
        except Exception as e:
            raise Exception(f"Failed to store file {filename}: {str(e)}")
    
    async def get_file(self, object_path: str) -> bytes:
        """Retrieve file content from object storage"""
        
        try:
            if settings.is_development:
                # MinIO
                response = await asyncio.get_event_loop().run_in_executor(
                    None,
                    self.client.get_object,
                    self.bucket_name,
                    object_path
                )
                return response.read()
            else:
                # S3
                response = await asyncio.get_event_loop().run_in_executor(
                    None,
                    self.client.get_object,
                    **{
                        'Bucket': self.bucket_name,
                        'Key': object_path
                    }
                )
                return response['Body'].read()
                
        except Exception as e:
            raise Exception(f"Failed to retrieve file {object_path}: {str(e)}")
    
    async def delete_file(self, object_path: str) -> bool:
        """Delete file from object storage"""
        
        try:
            if settings.is_development:
                # MinIO
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    self.client.remove_object,
                    self.bucket_name,
                    object_path
                )
            else:
                # S3
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    self.client.delete_object,
                    **{
                        'Bucket': self.bucket_name,
                        'Key': object_path
                    }
                )
            
            return True
            
        except Exception as e:
            print(f"Failed to delete file {object_path}: {str(e)}")
            return False
    
    async def list_files(self, prefix: str = "", limit: int = 1000) -> List[dict]:
        """List files in object storage with optional prefix filter"""
        
        try:
            if settings.is_development:
                # MinIO
                objects = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: list(self.client.list_objects(self.bucket_name, prefix=prefix, recursive=True))
                )
                
                return [
                    {
                        'key': obj.object_name,
                        'size': obj.size,
                        'last_modified': obj.last_modified,
                        'etag': obj.etag
                    }
                    for obj in objects[:limit]
                ]
            else:
                # S3
                response = await asyncio.get_event_loop().run_in_executor(
                    None,
                    self.client.list_objects_v2,
                    **{
                        'Bucket': self.bucket_name,
                        'Prefix': prefix,
                        'MaxKeys': limit
                    }
                )
                
                return [
                    {
                        'key': obj['Key'],
                        'size': obj['Size'],
                        'last_modified': obj['LastModified'],
                        'etag': obj['ETag']
                    }
                    for obj in response.get('Contents', [])
                ]
                
        except Exception as e:
            raise Exception(f"Failed to list files with prefix {prefix}: {str(e)}")
    
    async def get_file_url(self, object_path: str, expires_in: int = 3600) -> str:
        """Generate a pre-signed URL for file access"""
        
        try:
            if settings.is_development:
                # MinIO
                url = await asyncio.get_event_loop().run_in_executor(
                    None,
                    self.client.presigned_get_object,
                    self.bucket_name,
                    object_path,
                    expires_in
                )
                return url
            else:
                # S3
                url = await asyncio.get_event_loop().run_in_executor(
                    None,
                    self.client.generate_presigned_url,
                    'get_object',
                    {'Bucket': self.bucket_name, 'Key': object_path},
                    expires_in
                )
                return url
                
        except Exception as e:
            raise Exception(f"Failed to generate URL for {object_path}: {str(e)}")
    
    def get_file_info(self, object_path: str) -> dict:
        """Get file metadata"""
        
        try:
            if settings.is_development:
                # MinIO
                stat = self.client.stat_object(self.bucket_name, object_path)
                return {
                    'size': stat.size,
                    'last_modified': stat.last_modified,
                    'etag': stat.etag,
                    'content_type': stat.content_type
                }
            else:
                # S3
                response = self.client.head_object(Bucket=self.bucket_name, Key=object_path)
                return {
                    'size': response['ContentLength'],
                    'last_modified': response['LastModified'],
                    'etag': response['ETag'],
                    'content_type': response['ContentType']
                }
                
        except Exception as e:
            raise Exception(f"Failed to get file info for {object_path}: {str(e)}")
