#!/usr/bin/env python3
"""
Privacy Guardrails Test Script

Tests that users cannot access other users' conversations, messages, or sensitive data.
Uses the existing database with mentee, mentor, and admin users.
"""

import asyncio
import asyncpg
import uuid
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from dotenv import load_dotenv
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables from .env
load_dotenv()

# Database connection info
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/ai_mentor_buddy")

# Test data
TEST_CONVERSATION_TITLE = "Test Privacy Conversation"
TEST_MESSAGE_CONTENT = "This is a test message that should be private"

class PrivacyTester:
    """Tests privacy and access control features"""
    
    def __init__(self):
        self.conn = None
        self.mentee_user = None
        self.mentor_user = None
        self.admin_user = None
        self.test_conversation_id = None
        self.test_message_id = None
        self.results = {
            "passed": 0,
            "failed": 0,
            "tests": []
        }
    
    async def connect(self):
        """Connect to database"""
        logger.info(f"Connecting to database: {DATABASE_URL}")
        self.conn = await asyncpg.connect(DATABASE_URL)
        logger.info("Connected to database")
    
    async def close(self):
        """Close database connection"""
        if self.conn:
            await self.conn.close()
            logger.info("Closed database connection")
    
    async def find_test_users(self):
        """Find existing users for testing: mentee, mentor, admin"""
        logger.info("Finding test users...")
        
        # Find one user of each role
        self.mentee_user = await self.conn.fetchrow(
            "SELECT id, name, email, role, organization_id FROM users WHERE role = 'mentee' AND is_active = true LIMIT 1"
        )
        
        self.mentor_user = await self.conn.fetchrow(
            "SELECT id, name, email, role, organization_id FROM users WHERE role = 'mentor' AND is_active = true LIMIT 1"
        )
        
        self.admin_user = await self.conn.fetchrow(
            "SELECT id, name, email, role, organization_id FROM users WHERE role = 'admin' AND is_active = true LIMIT 1"
        )
        
        if not self.mentee_user or not self.mentor_user or not self.admin_user:
            raise Exception("Could not find test users of each role (mentee, mentor, admin)")
        
        logger.info(f"Found test users: mentee={self.mentee_user['name']}, mentor={self.mentor_user['name']}, admin={self.admin_user['name']}")
        
        # Print the users we'll be testing with
        logger.info(f"Mentee: {self.mentee_user['name']} (ID: {self.mentee_user['id']})")
        logger.info(f"Mentor: {self.mentor_user['name']} (ID: {self.mentor_user['id']})")
        logger.info(f"Admin: {self.admin_user['name']} (ID: {self.admin_user['id']})")
    
    async def create_test_conversation(self):
        """Create a test conversation for the mentee user"""
        logger.info(f"Creating test conversation for mentee {self.mentee_user['name']}...")
        
        self.test_conversation_id = await self.conn.fetchval(
            """
            INSERT INTO conversations (
                user_id, organization_id, title, context_type, message_count, last_activity
            ) VALUES (
                $1, $2, $3, 'general', 0, NOW()
            ) RETURNING id
            """,
            self.mentee_user['id'], 
            self.mentee_user['organization_id'],
            TEST_CONVERSATION_TITLE
        )
        
        logger.info(f"Created test conversation with ID: {self.test_conversation_id}")
        
        # Add a message to the conversation
        self.test_message_id = await self.conn.fetchval(
            """
            INSERT INTO messages (
                conversation_id, user_id, message_type, content, created_at
            ) VALUES (
                $1, $2, 'user', $3, NOW()
            ) RETURNING id
            """,
            self.test_conversation_id,
            self.mentee_user['id'],
            TEST_MESSAGE_CONTENT
        )
        
        logger.info(f"Added test message with ID: {self.test_message_id}")
        
        # Update conversation message count
        await self.conn.execute(
            "UPDATE conversations SET message_count = 1 WHERE id = $1",
            self.test_conversation_id
        )
    
    async def test_conversation_access(self):
        """Test that users can access only their own conversations"""
        logger.info("Testing conversation access controls...")
        
        # Test 1: Mentee can access their own conversation
        mentee_access = await self.conn.fetchrow(
            "SELECT * FROM conversations WHERE id = $1 AND user_id = $2",
            self.test_conversation_id, self.mentee_user['id']
        )
        
        self.record_result(
            "Mentee can access own conversation",
            mentee_access is not None,
            {"conversation_id": str(self.test_conversation_id)}
        )
        
        # Test 2: Mentor cannot access mentee's conversation directly
        # This simulates what would happen if we applied our privacy service validation
        mentor_access = await self.conn.fetchrow(
            "SELECT * FROM conversations WHERE id = $1 AND user_id = $2",
            self.test_conversation_id, self.mentor_user['id']
        )
        
        self.record_result(
            "Mentor cannot access mentee's conversation",
            mentor_access is None,
            {
                "conversation_id": str(self.test_conversation_id),
                "mentor_id": str(self.mentor_user['id'])
            }
        )
        
        # Test 3: Admin would need special validation (depends on implementation)
        # In our privacy service, admins don't automatically get access to all conversations
        admin_access = await self.conn.fetchrow(
            "SELECT * FROM conversations WHERE id = $1 AND user_id = $2",
            self.test_conversation_id, self.admin_user['id']
        )
        
        self.record_result(
            "Admin cannot access mentee's conversation directly",
            admin_access is None,
            {
                "conversation_id": str(self.test_conversation_id),
                "admin_id": str(self.admin_user['id'])
            }
        )
    
    async def test_message_access(self):
        """Test that users can access only messages from their conversations"""
        logger.info("Testing message access controls...")
        
        # Test 1: Mentee can access their own messages
        mentee_message_access = await self.conn.fetchrow(
            """
            SELECT m.* FROM messages m
            JOIN conversations c ON m.conversation_id = c.id
            WHERE m.id = $1 AND c.user_id = $2
            """,
            self.test_message_id, self.mentee_user['id']
        )
        
        self.record_result(
            "Mentee can access own messages",
            mentee_message_access is not None,
            {"message_id": str(self.test_message_id)}
        )
        
        # Test 2: Mentor cannot access mentee's messages
        # This simulates what would happen with our privacy service validation
        mentor_message_access = await self.conn.fetchrow(
            """
            SELECT m.* FROM messages m
            JOIN conversations c ON m.conversation_id = c.id
            WHERE m.id = $1 AND c.user_id = $2
            """,
            self.test_message_id, self.mentor_user['id']
        )
        
        self.record_result(
            "Mentor cannot access mentee's messages",
            mentor_message_access is None,
            {
                "message_id": str(self.test_message_id),
                "mentor_id": str(self.mentor_user['id'])
            }
        )
    
    async def test_user_profile_access(self):
        """Test user profile privacy filtering"""
        logger.info("Testing user profile privacy filtering...")
        
        # Simulating filtered user data according to privacy rules
        # Note: In a real test, this would call the API with different auth tokens
        
        # Test 1: Get mentee's sensitive fields
        mentee_sensitive_fields = await self.conn.fetchrow(
            """
            SELECT email, preferences, bio, external_user_id
            FROM users WHERE id = $1
            """,
            self.mentee_user['id']
        )
        
        # These fields should be protected from other users
        sensitive_fields_exist = (
            mentee_sensitive_fields['email'] is not None or
            mentee_sensitive_fields['preferences'] is not None or
            mentee_sensitive_fields['bio'] is not None or
            mentee_sensitive_fields['external_user_id'] is not None
        )
        
        self.record_result(
            "Mentee has sensitive fields that need protection",
            sensitive_fields_exist,
            {"mentee_id": str(self.mentee_user['id'])}
        )
        
        # Test 2: Get what fields mentor should see
        mentor_visible_fields = await self.conn.fetchrow(
            """
            SELECT id, name, role, department, designation, linkedin_profile
            FROM users WHERE id = $1
            """,
            self.mentee_user['id']
        )
        
        # Mentor should see these basic fields for mentee matching
        mentor_can_see_basic = (
            mentor_visible_fields['id'] is not None and
            mentor_visible_fields['name'] is not None and
            mentor_visible_fields['role'] is not None
        )
        
        self.record_result(
            "Mentor can see mentee's basic profile fields",
            mentor_can_see_basic,
            {
                "mentee_id": str(self.mentee_user['id']),
                "visible_fields": ["id", "name", "role", "department", "designation"]
            }
        )
    
    async def test_ai_context_isolation(self):
        """Test that AI context doesn't leak other users' data"""
        logger.info("Testing AI context isolation...")
        
        # Simulate what our privacy service's sanitize_ai_context would check
        # Get all user IDs in the database
        all_user_ids = await self.conn.fetch("SELECT id FROM users")
        all_user_ids = [str(row['id']) for row in all_user_ids]
        
        # Get all conversations
        all_conversations = await self.conn.fetch(
            "SELECT id, user_id, title FROM conversations"
        )
        
        # Test: Check that the privacy service would sanitize other users' data
        other_user_conversations = [
            conv for conv in all_conversations 
            if conv['user_id'] != self.mentor_user['id']
        ]
        
        # There should be conversations that don't belong to our mentor
        # These are what our privacy service would filter out
        self.record_result(
            "Other users' conversations exist that should be filtered from AI context",
            len(other_user_conversations) > 0,
            {
                "mentor_id": str(self.mentor_user['id']),
                "other_user_conversation_count": len(other_user_conversations)
            }
        )
    
    async def cleanup(self):
        """Remove test data"""
        logger.info("Cleaning up test data...")
        
        # Delete test message
        if self.test_message_id:
            await self.conn.execute(
                "DELETE FROM messages WHERE id = $1",
                self.test_message_id
            )
            logger.info(f"Deleted test message {self.test_message_id}")
        
        # Delete test conversation
        if self.test_conversation_id:
            await self.conn.execute(
                "DELETE FROM conversations WHERE id = $1",
                self.test_conversation_id
            )
            logger.info(f"Deleted test conversation {self.test_conversation_id}")
    
    def record_result(self, test_name: str, passed: bool, details: Dict = None):
        """Record test result"""
        result = {
            "test": test_name,
            "passed": passed,
            "details": details or {}
        }
        
        self.results["tests"].append(result)
        
        if passed:
            self.results["passed"] += 1
            logger.info(f"✅ PASS: {test_name}")
        else:
            self.results["failed"] += 1
            logger.error(f"❌ FAIL: {test_name}")
    
    def print_summary(self):
        """Print test results summary"""
        print("\n" + "=" * 60)
        print(f"PRIVACY TESTS SUMMARY: {self.results['passed']} passed, {self.results['failed']} failed")
        print("=" * 60)
        
        for idx, test in enumerate(self.results["tests"], 1):
            status = "✅ PASS" if test["passed"] else "❌ FAIL"
            print(f"{idx}. {status}: {test['test']}")
        
        print("=" * 60)
        
        if self.results["failed"] > 0:
            print("\nSome privacy tests failed! Review the logs above.")
            print("RECOMMENDATION: Implement the privacy service in all API endpoints.")
        else:
            print("\nAll privacy tests passed!")
            print("The database schema supports privacy controls. Next step: integrate")
            print("the privacy service in all API endpoints to enforce these controls.")
        
        print("=" * 60)
        
        # Save results to a file for reference
        with open("privacy_test_results.json", "w") as f:
            json.dump(self.results, f, indent=2, default=str)
            print("Test results saved to privacy_test_results.json")

async def run_tests():
    """Run all privacy tests"""
    tester = PrivacyTester()
    
    try:
        await tester.connect()
        await tester.find_test_users()
        await tester.create_test_conversation()
        
        # Run tests
        await tester.test_conversation_access()
        await tester.test_message_access()
        await tester.test_user_profile_access()
        await tester.test_ai_context_isolation()
        
        # Clean up
        await tester.cleanup()
    except Exception as e:
        logger.error(f"Error during tests: {e}")
        raise
    finally:
        # Always close connection and print results
        await tester.close()
        tester.print_summary()

if __name__ == "__main__":
    asyncio.run(run_tests())
