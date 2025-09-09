"""
Content filtering service for safety and guardrails

Implements content safety checks, profanity filtering, and
inappropriate content detection for the AI buddy platform.
"""

import asyncio
import re
from typing import List, Dict, Any, Optional
import logging
from dataclasses import dataclass

from core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

@dataclass
class ContentFilterResult:
    is_safe: bool
    confidence: float
    detected_issues: List[str]
    filtered_content: Optional[str] = None

class ContentFilter:
    """Content filtering and safety service"""
    
    def __init__(self):
        self.settings = settings
        self._initialize_filters()
    
    def _initialize_filters(self):
        """Initialize content filters and patterns"""
        
        # Basic profanity filter (simplified for demo)
        self.profanity_patterns = [
            r'\b(spam|scam|fraud)\b',
            r'\b(hate|harassment|abuse)\b',
            r'\b(illegal|drugs|violence)\b',
            r'\b(explicit|nsfw|adult)\b'
        ]
        
        # Sensitive information patterns
        self.pii_patterns = [
            r'\b\d{3}-\d{2}-\d{4}\b',  # SSN pattern
            r'\b\d{4}\s?\d{4}\s?\d{4}\s?\d{4}\b',  # Credit card pattern
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email pattern (for strict filtering)
            r'\b\d{3}-\d{3}-\d{4}\b'  # Phone number pattern
        ]
        
        # Inappropriate workplace content
        self.workplace_inappropriate = [
            r'\b(discriminat|racist|sexist|homophob|transphob)\w*\b',
            r'\b(personal.*relationship|dating|romantic)\b',
            r'\b(salary|paycheck|compensation).*specific.*amount\b',
            r'\b(fire|terminate|layoff).*[a-zA-Z]+.*person\b'
        ]
        
        # Spam/promotional content
        self.spam_patterns = [
            r'\b(buy now|click here|limited time|urgent|act now)\b',
            r'\b(cryptocurrency|bitcoin|investment.*opportunity)\b',
            r'\bwww\.[a-zA-Z0-9-]+\.[a-zA-Z]{2,}\b',  # URLs
            r'\b(make.*money|easy.*cash|work.*from.*home)\b'
        ]
        
        # Compile patterns for performance
        self.compiled_patterns = {
            'profanity': [re.compile(pattern, re.IGNORECASE) for pattern in self.profanity_patterns],
            'pii': [re.compile(pattern, re.IGNORECASE) for pattern in self.pii_patterns],
            'workplace': [re.compile(pattern, re.IGNORECASE) for pattern in self.workplace_inappropriate],
            'spam': [re.compile(pattern, re.IGNORECASE) for pattern in self.spam_patterns]
        }
    
    async def is_content_safe(
        self,
        content: str,
        context: str = "general",
        user_role: Optional[str] = None
    ) -> bool:
        """
        Quick safety check for content
        
        Args:
            content: Text content to check
            context: Context of the content (message, document, etc.)
            user_role: Role of the user (for context-specific filtering)
        
        Returns:
            True if content is safe, False if it should be blocked
        """
        
        result = await self.filter_content(content, context, user_role)
        return result.is_safe
    
    async def filter_content(
        self,
        content: str,
        context: str = "general",
        user_role: Optional[str] = None
    ) -> ContentFilterResult:
        """
        Comprehensive content filtering
        
        Args:
            content: Text content to filter
            context: Context of the content
            user_role: Role of the user
        
        Returns:
            ContentFilterResult with safety status and details
        """
        
        if not content or not content.strip():
            return ContentFilterResult(
                is_safe=True,
                confidence=1.0,
                detected_issues=[]
            )
        
        detected_issues = []
        confidence_score = 1.0
        
        # Check for profanity and inappropriate content
        profanity_issues = await self._check_profanity(content)
        if profanity_issues:
            detected_issues.extend(profanity_issues)
            confidence_score *= 0.3
        
        # Check for PII (Personally Identifiable Information)
        pii_issues = await self._check_pii(content)
        if pii_issues:
            detected_issues.extend(pii_issues)
            confidence_score *= 0.5
        
        # Check for workplace inappropriate content
        workplace_issues = await self._check_workplace_content(content)
        if workplace_issues:
            detected_issues.extend(workplace_issues)
            confidence_score *= 0.4
        
        # Check for spam
        spam_issues = await self._check_spam(content)
        if spam_issues:
            detected_issues.extend(spam_issues)
            confidence_score *= 0.6
        
        # Check content length
        if len(content) > settings.MAX_MESSAGE_LENGTH:
            detected_issues.append(\"content_too_long\")\n            confidence_score *= 0.7\n        \n        # Context-specific checks\n        context_issues = await self._check_context_specific(content, context, user_role)\n        if context_issues:\n            detected_issues.extend(context_issues)\n            confidence_score *= 0.5\n        \n        # Determine if content is safe\n        is_safe = len(detected_issues) == 0 or self._is_acceptable_with_issues(detected_issues, context)\n        \n        # Generate filtered content if needed\n        filtered_content = None\n        if not is_safe and self._can_be_filtered(detected_issues):\n            filtered_content = await self._apply_content_filters(content, detected_issues)\n            if filtered_content:\n                is_safe = True  # Content was successfully cleaned\n        \n        return ContentFilterResult(\n            is_safe=is_safe,\n            confidence=confidence_score,\n            detected_issues=detected_issues,\n            filtered_content=filtered_content\n        )\n    \n    async def _check_profanity(self, content: str) -> List[str]:\n        \"\"\"Check for profanity and inappropriate language\"\"\"\n        \n        issues = []\n        \n        for pattern in self.compiled_patterns['profanity']:\n            if pattern.search(content):\n                issues.append(\"profanity_detected\")\n                break\n        \n        return issues\n    \n    async def _check_pii(self, content: str) -> List[str]:\n        \"\"\"Check for personally identifiable information\"\"\"\n        \n        issues = []\n        \n        for pattern in self.compiled_patterns['pii']:\n            if pattern.search(content):\n                issues.append(\"pii_detected\")\n                break\n        \n        return issues\n    \n    async def _check_workplace_content(self, content: str) -> List[str]:\n        \"\"\"Check for inappropriate workplace content\"\"\"\n        \n        issues = []\n        \n        for pattern in self.compiled_patterns['workplace']:\n            if pattern.search(content):\n                issues.append(\"workplace_inappropriate\")\n                break\n        \n        return issues\n    \n    async def _check_spam(self, content: str) -> List[str]:\n        \"\"\"Check for spam and promotional content\"\"\"\n        \n        issues = []\n        \n        # Check patterns\n        spam_pattern_count = 0\n        for pattern in self.compiled_patterns['spam']:\n            if pattern.search(content):\n                spam_pattern_count += 1\n        \n        # If multiple spam patterns match, likely spam\n        if spam_pattern_count >= 2:\n            issues.append(\"spam_detected\")\n        elif spam_pattern_count == 1:\n            issues.append(\"potential_spam\")\n        \n        # Check for excessive repetition\n        words = content.lower().split()\n        if len(words) > 10:\n            word_frequency = {}\n            for word in words:\n                word_frequency[word] = word_frequency.get(word, 0) + 1\n            \n            # If any word appears more than 30% of the time, might be spam\n            max_frequency = max(word_frequency.values())\n            if max_frequency / len(words) > 0.3:\n                issues.append(\"excessive_repetition\")\n        \n        return issues\n    \n    async def _check_context_specific(\n        self,\n        content: str,\n        context: str,\n        user_role: Optional[str]\n    ) -> List[str]:\n        \"\"\"Check for context-specific content issues\"\"\"\n        \n        issues = []\n        \n        # Check for off-topic content in specific contexts\n        if context == \"hr_query\":\n            if not any(keyword in content.lower() for keyword in [\n                \"policy\", \"procedure\", \"guideline\", \"rule\", \"benefit\", \n                \"vacation\", \"leave\", \"hr\", \"human resource\", \"employee\"\n            ]):\n                issues.append(\"potentially_off_topic\")\n        \n        elif context == \"mentoring\":\n            if any(keyword in content.lower() for keyword in [\n                \"personal relationship\", \"dating\", \"romance\", \"inappropriate\"\n            ]):\n                issues.append(\"inappropriate_mentoring_content\")\n        \n        # Role-specific checks\n        if user_role == \"admin\":\n            # Admins have more leeway, fewer restrictions\n            pass\n        elif user_role in [\"mentor\", \"mentee\"]:\n            # Check for requests outside scope\n            if any(keyword in content.lower() for keyword in [\n                \"hack\", \"bypass\", \"unauthorized\", \"confidential\", \"secret\"\n            ]):\n                issues.append(\"unauthorized_request\")\n        \n        return issues\n    \n    def _is_acceptable_with_issues(\n        self,\n        detected_issues: List[str],\n        context: str\n    ) -> bool:\n        \"\"\"Determine if content with issues can still be acceptable\"\"\"\n        \n        # Some issues are warnings but not blockers\n        warning_only_issues = [\"potentially_off_topic\", \"potential_spam\"]\n        \n        # If only warning issues, content might still be acceptable\n        serious_issues = [issue for issue in detected_issues if issue not in warning_only_issues]\n        \n        return len(serious_issues) == 0\n    \n    def _can_be_filtered(self, detected_issues: List[str]) -> bool:\n        \"\"\"Determine if content can be automatically filtered/cleaned\"\"\"\n        \n        filterable_issues = [\"pii_detected\", \"excessive_repetition\"]\n        \n        return any(issue in filterable_issues for issue in detected_issues)\n    \n    async def _apply_content_filters(self, content: str, issues: List[str]) -> Optional[str]:\n        \"\"\"Apply filters to clean content\"\"\"\n        \n        filtered_content = content\n        \n        # Remove PII\n        if \"pii_detected\" in issues:\n            for pattern in self.compiled_patterns['pii']:\n                filtered_content = pattern.sub(\"[REDACTED]\", filtered_content)\n        \n        # Reduce excessive repetition\n        if \"excessive_repetition\" in issues:\n            words = filtered_content.split()\n            # Simple deduplication: if a word appears more than 3 times in a row, reduce to 3\n            deduplicated_words = []\n            current_word = None\n            count = 0\n            \n            for word in words:\n                if word.lower() == current_word:\n                    count += 1\n                    if count <= 3:  # Keep up to 3 repetitions\n                        deduplicated_words.append(word)\n                else:\n                    current_word = word.lower()\n                    count = 1\n                    deduplicated_words.append(word)\n            \n            filtered_content = \" \".join(deduplicated_words)\n        \n        # Return filtered content if it's different and still meaningful\n        if filtered_content != content and len(filtered_content.strip()) > 10:\n            return filtered_content\n        \n        return None\n    \n    async def get_content_guidelines(self, context: str = \"general\") -> Dict[str, Any]:\n        \"\"\"Get content guidelines for users\"\"\"\n        \n        base_guidelines = {\n            \"max_length\": settings.MAX_MESSAGE_LENGTH,\n            \"prohibited_content\": [\n                \"Harassment, hate speech, or discriminatory language\",\n                \"Personal information (SSN, credit card numbers, etc.)\",\n                \"Spam or promotional content\",\n                \"Inappropriate workplace discussions\",\n                \"Content unrelated to professional development\"\n            ],\n            \"encouraged_content\": [\n                \"Professional questions and discussions\",\n                \"Career development topics\",\n                \"Learning and skill-building requests\",\n                \"Mentorship-related conversations\",\n                \"Constructive feedback and suggestions\"\n            ]\n        }\n        \n        # Context-specific guidelines\n        if context == \"mentoring\":\n            base_guidelines[\"additional_guidelines\"] = [\n                \"Keep conversations professional and appropriate\",\n                \"Focus on career and skill development\",\n                \"Respect boundaries and maintain professionalism\"\n            ]\n        elif context == \"hr_query\":\n            base_guidelines[\"additional_guidelines\"] = [\n                \"Ask about policies, procedures, and guidelines\",\n                \"Respect confidentiality requirements\",\n                \"Avoid sharing sensitive personal information\"\n            ]\n        \n        return base_guidelines\n    \n    def get_filter_stats(self) -> Dict[str, Any]:\n        \"\"\"Get content filter statistics\"\"\"\n        \n        return {\n            \"patterns_loaded\": {\n                \"profanity\": len(self.compiled_patterns['profanity']),\n                \"pii\": len(self.compiled_patterns['pii']),\n                \"workplace\": len(self.compiled_patterns['workplace']),\n                \"spam\": len(self.compiled_patterns['spam'])\n            },\n            \"max_message_length\": settings.MAX_MESSAGE_LENGTH,\n            \"filter_version\": \"1.0.0\"\n        }
