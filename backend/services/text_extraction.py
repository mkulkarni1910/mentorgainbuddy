"""
Text extraction service for processing various document types

Supports extraction from PDF, Word documents, plain text, and other formats
to prepare content for AI processing and embedding generation.
"""

import asyncio
from typing import Optional, Dict, Any
import io
import tempfile
import os
from pathlib import Path

# Document processing libraries
try:
    import pypdf2
    from pypdf2 import PdfReader
except ImportError:
    pypdf2 = None
    PdfReader = None

try:
    from docx import Document as DocxDocument
except ImportError:
    DocxDocument = None

try:
    import python_docx2txt as docx2txt
except ImportError:
    docx2txt = None

try:
    import pptx
    from pptx import Presentation
except ImportError:
    pptx = None
    Presentation = None

import re
from core.config import get_settings

settings = get_settings()

class TextExtractionService:
    """Service for extracting text content from various document formats"""
    
    def __init__(self):
        self.settings = settings
        self.supported_types = {
            'application/pdf': self._extract_from_pdf,
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': self._extract_from_docx,
            'application/vnd.openxmlformats-officedocument.presentationml.presentation': self._extract_from_pptx,
            'application/msword': self._extract_from_doc,
            'text/plain': self._extract_from_text,
            'text/html': self._extract_from_html,
            'application/rtf': self._extract_from_rtf,
        }
    
    async def extract_text(self, file_content: bytes, mime_type: str) -> str:
        """Extract text content from file based on MIME type"""
        
        if mime_type not in self.supported_types:
            raise ValueError(f"Unsupported document type: {mime_type}")
        
        try:
            # Run extraction in thread pool to avoid blocking
            extracted_text = await asyncio.get_event_loop().run_in_executor(
                None,
                self.supported_types[mime_type],
                file_content
            )
            
            # Clean and normalize text
            return self._clean_text(extracted_text)
            
        except Exception as e:
            # Fallback to basic text extraction
            try:
                return self._clean_text(file_content.decode('utf-8', errors='ignore'))
            except Exception:
                raise Exception(f"Failed to extract text from document: {str(e)}")
    
    def _extract_from_pdf(self, file_content: bytes) -> str:
        """Extract text from PDF document"""
        
        if not PdfReader:
            raise ImportError("pypdf2 library not available for PDF processing")
        
        try:
            # Create a file-like object from bytes
            pdf_file = io.BytesIO(file_content)
            reader = PdfReader(pdf_file)
            
            text_content = []
            for page in reader.pages:
                text_content.append(page.extract_text())
            
            return "\\n".join(text_content)
            
        except Exception as e:
            raise Exception(f"Error extracting text from PDF: {str(e)}")
    
    def _extract_from_docx(self, file_content: bytes) -> str:
        """Extract text from Word document (.docx)"""
        
        if not DocxDocument and not docx2txt:
            raise ImportError("python-docx or docx2txt library not available for Word processing")
        
        try:
            # Save to temporary file for processing
            with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as temp_file:
                temp_file.write(file_content)
                temp_file_path = temp_file.name
            
            try:
                if docx2txt:
                    # Use docx2txt if available (simpler)
                    text = docx2txt.process(temp_file_path)
                elif DocxDocument:
                    # Use python-docx
                    doc = DocxDocument(temp_file_path)
                    paragraphs = [paragraph.text for paragraph in doc.paragraphs]
                    text = "\\n".join(paragraphs)
                else:
                    raise ImportError("No suitable Word document processor available")
                
                return text
                
            finally:
                # Clean up temporary file
                os.unlink(temp_file_path)
                
        except Exception as e:
            raise Exception(f"Error extracting text from Word document: {str(e)}")
    
    def _extract_from_pptx(self, file_content: bytes) -> str:
        """Extract text from PowerPoint presentation (.pptx)"""
        
        if not Presentation:
            raise ImportError("python-pptx library not available for PowerPoint processing")
        
        try:
            # Save to temporary file for processing
            with tempfile.NamedTemporaryFile(suffix='.pptx', delete=False) as temp_file:
                temp_file.write(file_content)
                temp_file_path = temp_file.name
            
            try:
                prs = Presentation(temp_file_path)
                text_content = []
                
                for slide in prs.slides:
                    slide_text = []
                    for shape in slide.shapes:
                        if hasattr(shape, "text"):
                            slide_text.append(shape.text)
                    
                    if slide_text:
                        text_content.append("\\n".join(slide_text))
                
                return "\\n\\n".join(text_content)
                
            finally:
                # Clean up temporary file
                os.unlink(temp_file_path)
                
        except Exception as e:
            raise Exception(f"Error extracting text from PowerPoint: {str(e)}")
    
    def _extract_from_doc(self, file_content: bytes) -> str:
        """Extract text from legacy Word document (.doc)"""
        
        # For .doc files, we'd need additional libraries like antiword or python-docx2txt
        # For now, return a placeholder
        raise NotImplementedError("Legacy .doc format not yet supported. Please convert to .docx")
    
    def _extract_from_text(self, file_content: bytes) -> str:
        """Extract text from plain text file"""
        
        try:
            # Try UTF-8 first, fallback to other encodings
            encodings = ['utf-8', 'utf-16', 'latin-1', 'ascii']
            
            for encoding in encodings:
                try:
                    return file_content.decode(encoding)
                except UnicodeDecodeError:
                    continue
            
            # If all encodings fail, use utf-8 with error handling
            return file_content.decode('utf-8', errors='replace')
            
        except Exception as e:
            raise Exception(f"Error extracting text from plain text file: {str(e)}")
    
    def _extract_from_html(self, file_content: bytes) -> str:
        """Extract text from HTML file"""
        
        try:
            # Basic HTML tag removal using regex
            html_content = file_content.decode('utf-8', errors='ignore')
            
            # Remove script and style elements
            html_content = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
            html_content = re.sub(r'<style[^>]*>.*?</style>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
            
            # Remove HTML tags
            html_content = re.sub(r'<[^>]+>', '', html_content)
            
            # Decode HTML entities
            import html
            html_content = html.unescape(html_content)
            
            return html_content
            
        except Exception as e:
            raise Exception(f"Error extracting text from HTML: {str(e)}")
    
    def _extract_from_rtf(self, file_content: bytes) -> str:
        """Extract text from RTF file"""
        
        try:
            # Basic RTF processing - remove RTF control words
            rtf_content = file_content.decode('utf-8', errors='ignore')
            
            # Remove RTF control words and formatting
            rtf_content = re.sub(r'\\[a-z]+\d*', '', rtf_content)
            rtf_content = re.sub(r'[{}]', '', rtf_content)
            rtf_content = re.sub(r'\\\\', '', rtf_content)
            
            return rtf_content.strip()
            
        except Exception as e:
            raise Exception(f"Error extracting text from RTF: {str(e)}")
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize extracted text"""
        
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = re.sub(r'\\s+', ' ', text)
        
        # Remove control characters except newlines and tabs
        text = re.sub(r'[\\x00-\\x08\\x0B\\x0C\\x0E-\\x1F\\x7F]', '', text)
        
        # Normalize line breaks
        text = re.sub(r'\\r\\n|\\r', '\\n', text)
        
        # Remove excessive line breaks
        text = re.sub(r'\\n{3,}', '\\n\\n', text)
        
        # Strip leading/trailing whitespace
        text = text.strip()
        
        return text
    
    def get_text_summary(self, text: str, max_length: int = 500) -> str:
        """Generate a summary of extracted text"""
        
        if not text:
            return ""
        
        # Clean text
        clean_text = self._clean_text(text)
        
        if len(clean_text) <= max_length:
            return clean_text
        
        # Find a good breaking point near the limit
        sentences = clean_text.split('. ')
        summary = ""
        
        for sentence in sentences:
            if len(summary + sentence + '. ') <= max_length:
                summary += sentence + '. '
            else:
                break
        
        if not summary:
            # If no complete sentences fit, truncate at word boundary
            words = clean_text.split()
            summary = ""
            for word in words:
                if len(summary + word + ' ') <= max_length:
                    summary += word + ' '
                else:
                    break
            summary = summary.strip() + '...'
        
        return summary.strip()
    
    def extract_metadata(self, file_content: bytes, mime_type: str) -> Dict[str, Any]:
        """Extract metadata from document"""
        
        metadata = {
            'mime_type': mime_type,
            'size': len(file_content),
            'text_length': 0,
            'page_count': None,
            'word_count': 0,
            'language': 'en'  # Default, could be detected
        }
        
        try:
            # Extract text to get length and word count
            text = asyncio.run(self.extract_text(file_content, mime_type))
            metadata['text_length'] = len(text)
            metadata['word_count'] = len(text.split())
            
            # Try to extract additional format-specific metadata
            if mime_type == 'application/pdf' and PdfReader:
                try:
                    pdf_file = io.BytesIO(file_content)
                    reader = PdfReader(pdf_file)
                    metadata['page_count'] = len(reader.pages)
                except:
                    pass
            
        except Exception:
            # Continue with basic metadata if text extraction fails
            pass
        
        return metadata
