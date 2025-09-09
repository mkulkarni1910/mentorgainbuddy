"""
Mentor recommender service for finding suitable mentors

Implements mentor matching algorithms based on skills, experience,
department, and user preferences for the AI buddy platform.
"""

import asyncio
from typing import List, Dict, Any, Optional
import logging
from dataclasses import dataclass
from sqlalchemy.orm import Session

from core.config import get_settings
from core.database import SessionLocal
from models.database import User, UserRole

settings = get_settings()
logger = logging.getLogger(__name__)

@dataclass
class MentorMatch:
    id: str
    name: str
    designation: str
    department: str
    expertise: List[str]
    match_score: float
    reasons: List[str]

class MentorRecommender:
    """Service for recommending suitable mentors"""
    
    def __init__(self):
        self.settings = settings
    
    async def find_mentors(
        self,
        user_id: str,
        query: str = "",
        preferences: Optional[Dict[str, Any]] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Find suitable mentors for a user
        
        Args:
            user_id: ID of the user seeking mentorship
            query: Search query or topic of interest
            preferences: User preferences for mentor matching
            limit: Maximum number of mentors to return
        
        Returns:
            List of mentor recommendations with match scores
        """
        
        try:
            with SessionLocal() as db:
                # Get the requesting user
                user = db.query(User).filter(User.id == user_id).first()
                if not user:
                    logger.warning(f"User {user_id} not found for mentor search")
                    return []
                
                # Get potential mentors (users with mentor role)
                potential_mentors = db.query(User).filter(
                    User.organization_id == user.organization_id,
                    User.role.in_([UserRole.MENTOR, UserRole.MENTOR_MENTEE]),
                    User.id != user_id,  # Exclude self
                    User.is_active == True
                ).all()
                
                if not potential_mentors:
                    return []
                
                # Score and rank mentors
                scored_mentors = []
                for mentor in potential_mentors:
                    score = await self._calculate_mentor_match_score(
                        user, mentor, query, preferences or {}
                    )
                    
                    if score > 0.1:  # Only include mentors with meaningful scores
                        scored_mentors.append({
                            "id": str(mentor.id),
                            "name": mentor.name,
                            "designation": mentor.designation or "Not specified",
                            "department": mentor.department or "Not specified", 
                            "linkedin_profile": mentor.linkedin_profile,
                            "expertise": self._extract_expertise(mentor),
                            "match_score": score,
                            "reasons": self._generate_match_reasons(user, mentor, query)
                        })
                
                # Sort by match score and return top results
                scored_mentors.sort(key=lambda x: x["match_score"], reverse=True)
                return scored_mentors[:limit]
                
        except Exception as e:
            logger.error(f"Error finding mentors for user {user_id}: {e}")
            return []
    
    async def _calculate_mentor_match_score(
        self,
        user: User,
        mentor: User,
        query: str,
        preferences: Dict[str, Any]
    ) -> float:
        """Calculate match score between user and potential mentor"""
        
        total_score = 0.0
        max_possible_score = 0.0
        
        # Department matching (weight: 0.3)
        department_weight = 0.3
        max_possible_score += department_weight
        
        if user.department and mentor.department:
            if user.department.lower() == mentor.department.lower():
                total_score += department_weight * 1.0  # Perfect match
            elif self._are_related_departments(user.department, mentor.department):
                total_score += department_weight * 0.7  # Related departments
            else:
                total_score += department_weight * 0.2  # Different but still some value
        else:
            total_score += department_weight * 0.5  # Neutral if missing data
        
        # Expertise matching based on query (weight: 0.4)
        expertise_weight = 0.4
        max_possible_score += expertise_weight
        
        if query:
            expertise_score = self._calculate_expertise_match(mentor, query)
            total_score += expertise_weight * expertise_score
        else:
            total_score += expertise_weight * 0.5  # Neutral if no query
        
        # Seniority/experience matching (weight: 0.2)
        seniority_weight = 0.2
        max_possible_score += seniority_weight
        
        seniority_score = self._calculate_seniority_match(user, mentor)
        total_score += seniority_weight * seniority_score
        
        # Preference matching (weight: 0.1)
        preference_weight = 0.1
        max_possible_score += preference_weight
        
        if preferences:
            preference_score = self._calculate_preference_match(mentor, preferences)
            total_score += preference_weight * preference_score
        else:
            total_score += preference_weight * 0.5  # Neutral if no preferences
        
        # Normalize score to 0-1 range
        return min(total_score / max_possible_score, 1.0) if max_possible_score > 0 else 0.0
    
    def _are_related_departments(self, dept1: str, dept2: str) -> bool:
        """Check if two departments are related"""
        
        # Define related department groups
        related_groups = [
            {"engineering", "development", "software", "tech", "it", "product"},
            {"sales", "business development", "account management", "revenue"},
            {"marketing", "growth", "brand", "communications", "pr"},
            {"hr", "human resources", "people", "talent", "recruiting"},
            {"finance", "accounting", "treasury", "fp&a", "financial"},
            {"operations", "ops", "supply chain", "logistics", "facilities"},
            {"legal", "compliance", "risk", "governance"},
            {"design", "ux", "ui", "creative", "brand design"}
        ]
        
        dept1_lower = dept1.lower()
        dept2_lower = dept2.lower()
        
        for group in related_groups:
            dept1_match = any(keyword in dept1_lower for keyword in group)
            dept2_match = any(keyword in dept2_lower for keyword in group)
            
            if dept1_match and dept2_match:
                return True
        
        return False
    
    def _calculate_expertise_match(self, mentor: User, query: str) -> float:
        """Calculate how well mentor's expertise matches the query"""
        
        # Extract keywords from query
        query_keywords = set(query.lower().split())
        
        # Common stop words to ignore
        stop_words = {"a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by", "about", "how", "what", "when", "where", "why", "can", "could", "would", "should", "is", "are", "was", "were"}
        query_keywords = query_keywords - stop_words
        
        if not query_keywords:
            return 0.5  # Neutral if no meaningful keywords
        
        # Check mentor's profile for keyword matches
        mentor_text = " ".join(filter(None, [
            mentor.designation or "",
            mentor.department or "",
            mentor.bio or "",
            str(mentor.preferences.get("mentoring_focus", [])) if mentor.preferences else ""
        ])).lower()
        
        # Calculate keyword overlap
        matches = sum(1 for keyword in query_keywords if keyword in mentor_text)
        
        if len(query_keywords) == 0:
            return 0.5
        
        overlap_score = matches / len(query_keywords)
        
        # Boost score for certain high-value matches
        career_keywords = {"career", "leadership", "management", "strategy", "growth"}
        if any(keyword in query_keywords for keyword in career_keywords):
            if any(keyword in mentor_text for keyword in {"senior", "lead", "manager", "director", "vp"}):
                overlap_score = min(overlap_score + 0.3, 1.0)
        
        return overlap_score
    
    def _calculate_seniority_match(self, user: User, mentor: User) -> float:
        """Calculate seniority compatibility"""
        
        # Define seniority levels based on designation
        def get_seniority_level(designation: str) -> int:
            if not designation:
                return 2  # Default middle level
            
            designation_lower = designation.lower()
            
            # Senior leadership
            if any(keyword in designation_lower for keyword in ["ceo", "cto", "vp", "vice president", "director"]):
                return 5
            
            # Management
            if any(keyword in designation_lower for keyword in ["manager", "lead", "principal", "staff"]):
                return 4
            
            # Senior individual contributors
            if any(keyword in designation_lower for keyword in ["senior", "sr."]):
                return 3
            
            # Regular individual contributors
            if any(keyword in designation_lower for keyword in ["engineer", "developer", "analyst", "specialist"]):
                return 2
            
            # Entry level
            if any(keyword in designation_lower for keyword in ["junior", "jr.", "intern", "associate"]):
                return 1
            
            return 2  # Default
        
        user_level = get_seniority_level(user.designation)
        mentor_level = get_seniority_level(mentor.designation)
        
        # Ideal gap is 1-3 levels (mentor should be more senior)
        level_gap = mentor_level - user_level
        
        if level_gap >= 1 and level_gap <= 3:
            return 1.0  # Perfect seniority gap
        elif level_gap == 0:
            return 0.7  # Same level, still valuable
        elif level_gap > 3:
            return 0.4  # Too senior, might be less accessible
        else:
            return 0.2  # Mentor is less senior, unusual but possible
    
    def _calculate_preference_match(self, mentor: User, preferences: Dict[str, Any]) -> float:
        """Calculate match based on user preferences"""
        
        score = 0.5  # Base neutral score
        
        # Check if mentor matches preferred departments
        preferred_departments = preferences.get("preferred_departments", [])
        if preferred_departments and mentor.department:
            if mentor.department in preferred_departments:
                score += 0.3
            elif any(self._are_related_departments(mentor.department, pref_dept) 
                    for pref_dept in preferred_departments):
                score += 0.2
        
        # Check if mentor matches preferred topics
        preferred_topics = preferences.get("topics_of_interest", [])
        if preferred_topics:
            mentor_focus = mentor.preferences.get("mentoring_focus", []) if mentor.preferences else []
            if any(topic in mentor_focus for topic in preferred_topics):
                score += 0.2
        
        return min(score, 1.0)
    
    def _extract_expertise(self, mentor: User) -> List[str]:
        """Extract mentor's areas of expertise"""
        
        expertise = []
        
        # Add department as expertise
        if mentor.department:
            expertise.append(mentor.department)
        
        # Add designation-based expertise
        if mentor.designation:
            designation_lower = mentor.designation.lower()
            
            if any(keyword in designation_lower for keyword in ["engineer", "developer", "tech"]):
                expertise.append("Software Development")
            
            if any(keyword in designation_lower for keyword in ["manager", "lead", "director"]):
                expertise.append("Leadership & Management")
            
            if any(keyword in designation_lower for keyword in ["product", "pm"]):
                expertise.append("Product Management")
            
            if any(keyword in designation_lower for keyword in ["design", "ux", "ui"]):
                expertise.append("Design & UX")
            
            if any(keyword in designation_lower for keyword in ["data", "analyst", "scientist"]):
                expertise.append("Data & Analytics")
        
        # Add from preferences
        if mentor.preferences and "mentoring_focus" in mentor.preferences:
            expertise.extend(mentor.preferences["mentoring_focus"])
        
        # Remove duplicates and return
        return list(set(expertise))
    
    def _generate_match_reasons(self, user: User, mentor: User, query: str) -> List[str]:
        """Generate human-readable reasons for the mentor match"""
        
        reasons = []
        
        # Department-based reasons
        if user.department and mentor.department:
            if user.department.lower() == mentor.department.lower():
                reasons.append(f"Same department ({mentor.department})")
            elif self._are_related_departments(user.department, mentor.department):
                reasons.append(f"Related department experience ({mentor.department})")
        
        # Seniority-based reasons
        if mentor.designation:
            if any(keyword in mentor.designation.lower() for keyword in ["senior", "lead", "manager", "director"]):
                reasons.append("Senior-level experience")
        
        # Query-based reasons
        if query:
            mentor_text = " ".join(filter(None, [
                mentor.designation or "",
                mentor.department or "",
                mentor.bio or ""
            ])).lower()
            
            query_words = [word for word in query.lower().split() if len(word) > 3]
            matching_concepts = [word for word in query_words if word in mentor_text]
            
            if matching_concepts:
                reasons.append(f"Expertise in {', '.join(matching_concepts[:2])}")
        
        # Default reasons if none found
        if not reasons:
            reasons.append("Active mentor in your organization")
        
        return reasons
    
    async def get_mentor_stats(self, organization_id: str) -> Dict[str, Any]:
        """Get mentor statistics for an organization"""
        
        try:
            with SessionLocal() as db:
                total_mentors = db.query(User).filter(
                    User.organization_id == organization_id,
                    User.role.in_([UserRole.MENTOR, UserRole.MENTOR_MENTEE]),
                    User.is_active == True
                ).count()
                
                # Get department distribution
                mentor_departments = db.query(User.department).filter(
                    User.organization_id == organization_id,
                    User.role.in_([UserRole.MENTOR, UserRole.MENTOR_MENTEE]),
                    User.is_active == True,
                    User.department.isnot(None)
                ).all()
                
                dept_counts = {}
                for (dept,) in mentor_departments:
                    dept_counts[dept] = dept_counts.get(dept, 0) + 1
                
                return {
                    "total_mentors": total_mentors,
                    "department_distribution": dept_counts,
                    "most_common_departments": sorted(
                        dept_counts.items(), 
                        key=lambda x: x[1], 
                        reverse=True
                    )[:5]
                }
                
        except Exception as e:
            logger.error(f"Error getting mentor stats: {e}")
            return {
                "total_mentors": 0,
                "department_distribution": {},
                "most_common_departments": []
            }
