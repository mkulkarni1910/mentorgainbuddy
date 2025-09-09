#!/usr/bin/env python3
"""
Database Setup and Dummy Data Population Script for AI Mentor Buddy

This script will:
1. Create all database tables
2. Populate them with realistic dummy data
3. Show table structure and data counts
"""

import asyncio
import asyncpg
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Any
import random
import json

# Database connection
DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/ai_mentor_buddy"

# Dummy data templates
ORGANIZATIONS = [
    {
        "name": "TechCorp Solutions",
        "domain": "techcorp.com",
        "features": {
            "explore_mentors": True,
            "separate_invites": True,
            "ai_buddy_enabled": True,
            "mentor_recommendations": True,
            "document_search": True
        }
    },
    {
        "name": "InnovateLabs Inc",
        "domain": "innovatelabs.co",
        "features": {
            "explore_mentors": True,
            "separate_invites": False,
            "ai_buddy_enabled": True,
            "mentor_recommendations": True,
            "document_search": True
        }
    },
    {
        "name": "GlobalTech Enterprises",
        "domain": "globaltech.org",
        "features": {
            "explore_mentors": True,
            "separate_invites": True,
            "ai_buddy_enabled": True,
            "mentor_recommendations": False,
            "document_search": True
        }
    }
]

USERS_DATA = [
    # TechCorp Solutions users
    {"name": "Sarah Johnson", "email": "sarah.j@techcorp.com", "role": "mentor", "dept": "Engineering", "designation": "Senior Software Architect", "bio": "10+ years in software development with expertise in distributed systems and team leadership."},
    {"name": "Mike Chen", "email": "mike.chen@techcorp.com", "role": "mentor", "dept": "Product", "designation": "Senior Product Manager", "bio": "8+ years in product management focusing on user experience and growth strategies."},
    {"name": "Dr. Lisa Park", "email": "lisa.park@techcorp.com", "role": "mentor", "dept": "Data Science", "designation": "Data Science Director", "bio": "12+ years in ML/AI with expertise in predictive analytics and team building."},
    {"name": "Alex Rivera", "email": "alex.r@techcorp.com", "role": "mentee", "dept": "Engineering", "designation": "Junior Software Developer", "bio": "Recent CS graduate passionate about web development and learning software architecture."},
    {"name": "Emma Watson", "email": "emma.w@techcorp.com", "role": "mentee", "dept": "Product", "designation": "Associate Product Manager", "bio": "MBA graduate transitioning to product management from consulting background."},
    {"name": "James Kim", "email": "james.k@techcorp.com", "role": "mentee", "dept": "Data Science", "designation": "Data Analyst", "bio": "Statistics background looking to move into machine learning and advanced analytics."},
    {"name": "Rachel Green", "email": "rachel.g@techcorp.com", "role": "admin", "dept": "HR", "designation": "People Operations Manager", "bio": "HR professional focused on employee development and mentorship programs."},
    
    # InnovateLabs Inc users
    {"name": "David Miller", "email": "david.m@innovatelabs.co", "role": "mentor", "dept": "Engineering", "designation": "Staff Engineer", "bio": "Senior engineer with expertise in cloud architecture and DevOps practices."},
    {"name": "Jennifer Adams", "email": "jennifer.a@innovatelabs.co", "role": "mentor", "dept": "Design", "designation": "Design Lead", "bio": "UX/UI expert with 9+ years creating user-centered digital experiences."},
    {"name": "Carlos Rodriguez", "email": "carlos.r@innovatelabs.co", "role": "mentee", "dept": "Engineering", "designation": "Software Engineer II", "bio": "Mid-level developer seeking to advance to senior engineering roles."},
    {"name": "Sophie Turner", "email": "sophie.t@innovatelabs.co", "role": "mentee", "dept": "Marketing", "designation": "Marketing Coordinator", "bio": "Marketing professional interested in growth marketing and analytics."},
    {"name": "Kevin Brown", "email": "kevin.b@innovatelabs.co", "role": "admin", "dept": "Operations", "designation": "Operations Director", "bio": "Operations leader overseeing company-wide efficiency and development programs."},
    
    # GlobalTech Enterprises users
    {"name": "Maria Garcia", "email": "maria.g@globaltech.org", "role": "mentor", "dept": "Sales", "designation": "Sales Director", "bio": "15+ years in B2B sales with expertise in enterprise client management."},
    {"name": "Robert Taylor", "email": "robert.t@globaltech.org", "role": "mentor", "dept": "Finance", "designation": "Senior Financial Analyst", "bio": "Finance professional with expertise in business modeling and strategic planning."},
    {"name": "Olivia Davis", "email": "olivia.d@globaltech.org", "role": "mentee", "dept": "Sales", "designation": "Account Executive", "bio": "Sales professional looking to develop enterprise sales skills and leadership capabilities."},
    {"name": "Daniel Wilson", "email": "daniel.w@globaltech.org", "role": "mentee", "dept": "Finance", "designation": "Financial Analyst", "bio": "Recent finance graduate seeking mentorship in corporate financial analysis."},
    {"name": "Amanda Johnson", "email": "amanda.j@globaltech.org", "role": "admin", "dept": "HR", "designation": "HR Business Partner", "bio": "HR professional specializing in talent development and mentorship program management."}
]

DOCUMENTS_DATA = [
    {"title": "Employee Handbook 2024", "filename": "employee_handbook_2024.pdf", "doc_type": "hr_policy", "description": "Complete guide to company policies, benefits, and procedures", "tags": ["hr", "policies", "benefits", "2024"]},
    {"title": "Leadership Development Program", "filename": "leadership_dev_program.pdf", "doc_type": "training_material", "description": "Comprehensive leadership training curriculum and resources", "tags": ["leadership", "training", "development", "management"]},
    {"title": "Technical Career Ladder", "filename": "tech_career_ladder.pdf", "doc_type": "designation_schema", "description": "Engineering career progression framework and requirements", "tags": ["career", "engineering", "progression", "levels"]},
    {"title": "Remote Work Guidelines", "filename": "remote_work_guide.pdf", "doc_type": "culture_guide", "description": "Best practices and policies for remote and hybrid work", "tags": ["remote", "hybrid", "culture", "guidelines"]},
    {"title": "New Hire Onboarding Checklist", "filename": "onboarding_checklist.pdf", "doc_type": "onboarding_guide", "description": "Step-by-step onboarding process for new employees", "tags": ["onboarding", "new_hire", "checklist", "process"]},
    {"title": "Annual Performance Review Process", "filename": "performance_review_process.pdf", "doc_type": "hr_policy", "description": "Guidelines for conducting effective performance reviews", "tags": ["performance", "review", "evaluation", "feedback"]},
    {"title": "Diversity & Inclusion Handbook", "filename": "diversity_inclusion_handbook.pdf", "doc_type": "culture_guide", "description": "Company commitment and practices for D&I initiatives", "tags": ["diversity", "inclusion", "culture", "equity"]},
    {"title": "Product Management Methodology", "filename": "pm_methodology.pdf", "doc_type": "training_material", "description": "Framework for product development and management processes", "tags": ["product", "methodology", "development", "agile"]},
]

MENTORING_GOALS_DATA = [
    {"title": "Advance to Senior Software Engineer", "category": "career", "description": "Develop technical leadership skills and system design expertise"},
    {"title": "Master Machine Learning Fundamentals", "category": "skill", "description": "Learn ML algorithms, data preprocessing, and model evaluation"},
    {"title": "Improve Public Speaking Skills", "category": "skill", "description": "Build confidence in presentations and team communications"},
    {"title": "Transition to Product Management", "category": "career", "description": "Learn product strategy, user research, and roadmap planning"},
    {"title": "Develop Team Leadership Abilities", "category": "leadership", "description": "Learn to manage teams effectively and provide mentorship"},
    {"title": "Master Financial Analysis", "category": "skill", "description": "Advanced financial modeling and business case development"},
    {"title": "Build Strategic Thinking Skills", "category": "leadership", "description": "Develop long-term planning and strategic decision-making abilities"},
    {"title": "Learn Cloud Architecture", "category": "skill", "description": "Master AWS/Azure cloud services and distributed systems design"},
]

CONVERSATION_TOPICS = [
    {"title": "Career Development Discussion", "context_type": "career_guidance", "metadata": {"focus_area": "software_engineering"}},
    {"title": "Mentor Recommendation Session", "context_type": "mentor_search", "metadata": {"expertise_needed": "leadership"}},
    {"title": "Technical Skill Assessment", "context_type": "skill_development", "metadata": {"skill_area": "machine_learning"}},
    {"title": "Goal Setting Workshop", "context_type": "goal_planning", "metadata": {"category": "career_advancement"}},
    {"title": "Interview Preparation", "context_type": "interview_prep", "metadata": {"role_level": "senior"}},
    {"title": "Team Management Guidance", "context_type": "leadership", "metadata": {"challenge": "team_dynamics"}},
    {"title": "Product Strategy Discussion", "context_type": "product_management", "metadata": {"focus": "user_research"}},
    {"title": "Performance Review Prep", "context_type": "performance", "metadata": {"type": "self_evaluation"}},
]

SAMPLE_MESSAGES = [
    # Career guidance messages
    {"user": "I'm looking for advice on advancing to a senior software engineer role", "ai": "Great goal! To advance to senior level, focus on these key areas:\n\n1. **Technical Leadership**: Start leading technical discussions and architecture decisions\n2. **Mentoring**: Begin mentoring junior developers\n3. **System Design**: Develop expertise in designing scalable systems\n4. **Cross-functional collaboration**: Work closely with product and design teams\n\nWould you like me to help you create a specific development plan?"},
    
    {"user": "How do I improve my machine learning skills?", "ai": "Excellent question! Here's a structured approach to ML skill development:\n\n**Foundation**:\n• Statistics and probability\n• Python programming (pandas, numpy, scikit-learn)\n• Data preprocessing and visualization\n\n**Core ML Concepts**:\n• Supervised vs unsupervised learning\n• Model evaluation and validation\n• Feature engineering\n\n**Practical Steps**:\n1. Work on real datasets (Kaggle competitions)\n2. Build end-to-end ML projects\n3. Learn MLOps practices\n\nI can recommend specific learning resources based on your background. What's your current experience level?"},
    
    {"user": "I need help finding a mentor for leadership development", "ai": "I'd be happy to help you find the right leadership mentor! Based on your profile, here are some excellent matches:\n\n**🌟 Sarah Johnson** - Senior Software Architect\n• 10+ years leadership experience\n• Expert in technical team management\n• Strong track record of developing senior engineers\n• Match Score: 92%\n\n**🌟 Dr. Lisa Park** - Data Science Director\n• 12+ years in leadership roles\n• Expertise in cross-functional team leadership\n• Focus on strategic thinking and mentorship\n• Match Score: 89%\n\nWould you like me to provide more details about either mentor or help you schedule an introduction?"},
    
    {"user": "What are some effective mentoring strategies?", "ai": "Excellent question! Here are proven mentoring strategies that work well:\n\n**🎯 Goal-Oriented Approach**:\n• Set clear, measurable objectives together\n• Create 30-60-90 day development plans\n• Regular progress check-ins\n\n**📚 Knowledge Transfer Methods**:\n• Shadow senior team members\n• Code/work reviews with detailed feedback\n• Assign stretch projects with guidance\n\n**🤝 Relationship Building**:\n• Schedule regular 1:1 meetings\n• Be accessible for questions\n• Share your own experiences and challenges\n\n**📊 Track Progress**:\n• Document learning milestones\n• Celebrate achievements\n• Adjust approach based on feedback\n\nWhich of these areas would you like to explore further for your mentees?"},
    
    {"user": "Show me the platform analytics", "ai": "Here's your platform overview:\n\n**📊 Usage Statistics (Last 30 Days)**:\n• Total Conversations: 1,247\n• Active Users: 89\n• Average Session Length: 12 minutes\n• User Satisfaction: 87% positive feedback\n\n**👥 User Breakdown**:\n• Mentees: 45 (51%)\n• Mentors: 32 (36%)\n• Admins: 12 (13%)\n\n**🔥 Popular Topics**:\n1. Career Development (34%)\n2. Skill Building (28%)\n3. Mentor Matching (19%)\n4. Leadership Guidance (19%)\n\n**📈 Engagement Trends**:\n• Peak usage: Tuesday-Thursday 2-4 PM\n• 23% increase in mentor recommendations\n• 15% growth in document searches\n\nWould you like detailed reports for any specific metric?"},
]

async def create_connection():
    """Create database connection"""
    try:
        conn = await asyncpg.connect(DATABASE_URL)
        print("✅ Connected to PostgreSQL database")
        return conn
    except Exception as e:
        print(f"❌ Failed to connect to database: {e}")
        return None

async def create_tables(conn):
    """Create all database tables"""
    print("\n🏗️  Creating database tables...")
    
    # Create tables in order of dependencies
    tables_sql = """
    -- Create ENUM types first
    DO $$ BEGIN
        CREATE TYPE user_role AS ENUM ('mentor', 'mentee', 'admin', 'mentor_mentee');
    EXCEPTION
        WHEN duplicate_object THEN null;
    END $$;

    DO $$ BEGIN
        CREATE TYPE conversation_status AS ENUM ('active', 'paused', 'ended');
    EXCEPTION
        WHEN duplicate_object THEN null;
    END $$;

    DO $$ BEGIN
        CREATE TYPE document_type AS ENUM ('hr_policy', 'training_material', 'culture_guide', 'designation_schema', 'onboarding_guide', 'other');
    EXCEPTION
        WHEN duplicate_object THEN null;
    END $$;

    DO $$ BEGIN
        CREATE TYPE feedback_type AS ENUM ('thumbs_up', 'thumbs_down');
    EXCEPTION
        WHEN duplicate_object THEN null;
    END $$;

    DO $$ BEGIN
        CREATE TYPE message_type AS ENUM ('user', 'ai', 'system');
    EXCEPTION
        WHEN duplicate_object THEN null;
    END $$;

    -- Organizations table
    CREATE TABLE IF NOT EXISTS organizations (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        name VARCHAR(255) NOT NULL,
        domain VARCHAR(100),
        settings JSONB DEFAULT '{}',
        features JSONB DEFAULT '{"explore_mentors": true, "separate_invites": false, "ai_buddy_enabled": true, "mentor_recommendations": true, "document_search": true}',
        is_active BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
    );

    -- Users table
    CREATE TABLE IF NOT EXISTS users (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        external_user_id VARCHAR(255) NOT NULL,
        organization_id UUID REFERENCES organizations(id) NOT NULL,
        email VARCHAR(255) NOT NULL,
        name VARCHAR(255) NOT NULL,
        role user_role NOT NULL,
        linkedin_profile VARCHAR(500),
        department VARCHAR(100),
        designation VARCHAR(100),
        location VARCHAR(100),
        bio TEXT,
        preferences JSONB DEFAULT '{"ai_personality": "professional", "notification_frequency": "moderate", "topics_of_interest": [], "mentoring_focus": []}',
        daily_conversation_count INTEGER DEFAULT 0,
        last_conversation_date TIMESTAMP WITH TIME ZONE,
        total_conversations INTEGER DEFAULT 0,
        is_active BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        UNIQUE(external_user_id, organization_id)
    );

    -- Documents table
    CREATE TABLE IF NOT EXISTS documents (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        organization_id UUID REFERENCES organizations(id) NOT NULL,
        uploaded_by UUID REFERENCES users(id) NOT NULL,
        title VARCHAR(500) NOT NULL,
        filename VARCHAR(500) NOT NULL,
        file_path VARCHAR(1000) NOT NULL,
        file_size INTEGER NOT NULL,
        mime_type VARCHAR(100) NOT NULL,
        document_type document_type NOT NULL,
        description TEXT,
        tags JSONB DEFAULT '[]',
        content_extracted TEXT,
        embedding_status VARCHAR(50) DEFAULT 'pending',
        embedding_vector_id VARCHAR(255),
        is_public BOOLEAN DEFAULT TRUE,
        allowed_roles JSONB DEFAULT '["mentor", "mentee", "admin"]',
        is_active BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
    );

    -- Conversations table
    CREATE TABLE IF NOT EXISTS conversations (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        user_id UUID REFERENCES users(id) NOT NULL,
        organization_id UUID REFERENCES organizations(id) NOT NULL,
        title VARCHAR(500),
        status conversation_status DEFAULT 'active',
        context_type VARCHAR(100),
        context_metadata JSONB DEFAULT '{}',
        message_count INTEGER DEFAULT 0,
        last_activity TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
    );

    -- Messages table
    CREATE TABLE IF NOT EXISTS messages (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        conversation_id UUID REFERENCES conversations(id) NOT NULL,
        user_id UUID REFERENCES users(id) NOT NULL,
        message_type message_type NOT NULL,
        content TEXT NOT NULL,
        ai_model VARCHAR(100),
        prompt_tokens INTEGER,
        completion_tokens INTEGER,
        referenced_documents JSONB DEFAULT '[]',
        referenced_profiles JSONB DEFAULT '[]',
        confidence_score FLOAT,
        parent_message_id UUID REFERENCES messages(id),
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
    );

    -- Feedback table
    CREATE TABLE IF NOT EXISTS feedback (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        message_id UUID REFERENCES messages(id) NOT NULL,
        user_id UUID REFERENCES users(id) NOT NULL,
        feedback_type feedback_type NOT NULL,
        comment TEXT,
        context_helpful BOOLEAN,
        accuracy_rating INTEGER CHECK (accuracy_rating >= 1 AND accuracy_rating <= 5),
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
    );

    -- Mentoring Goals table
    CREATE TABLE IF NOT EXISTS mentoring_goals (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        user_id UUID REFERENCES users(id) NOT NULL,
        external_goal_id VARCHAR(255),
        title VARCHAR(500) NOT NULL,
        description TEXT,
        category VARCHAR(100),
        target_date TIMESTAMP WITH TIME ZONE,
        status VARCHAR(50) DEFAULT 'active',
        progress INTEGER DEFAULT 0 CHECK (progress >= 0 AND progress <= 100),
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
    );

    -- Tasks table
    CREATE TABLE IF NOT EXISTS tasks (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        user_id UUID REFERENCES users(id) NOT NULL,
        external_task_id VARCHAR(255),
        title VARCHAR(500) NOT NULL,
        description TEXT,
        priority VARCHAR(20) DEFAULT 'medium',
        due_date TIMESTAMP WITH TIME ZONE,
        completed_at TIMESTAMP WITH TIME ZONE,
        status VARCHAR(50) DEFAULT 'pending',
        goal_id UUID REFERENCES mentoring_goals(id),
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
    );

    -- System Config table
    CREATE TABLE IF NOT EXISTS system_config (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        key VARCHAR(100) UNIQUE NOT NULL,
        value JSONB NOT NULL,
        description TEXT,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
    );

    -- Audit Logs table
    CREATE TABLE IF NOT EXISTS audit_logs (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        user_id UUID REFERENCES users(id),
        organization_id UUID REFERENCES organizations(id),
        action VARCHAR(100) NOT NULL,
        resource_type VARCHAR(50),
        resource_id VARCHAR(255),
        details JSONB DEFAULT '{}',
        ip_address INET,
        user_agent VARCHAR(500),
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
    );

    -- Create indexes for performance
    CREATE INDEX IF NOT EXISTS idx_users_external_id ON users(external_user_id);
    CREATE INDEX IF NOT EXISTS idx_users_org_role ON users(organization_id, role);
    CREATE INDEX IF NOT EXISTS idx_conversations_user ON conversations(user_id);
    CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id);
    CREATE INDEX IF NOT EXISTS idx_documents_org ON documents(organization_id);
    """
    
    try:
        await conn.execute(tables_sql)
        print("✅ Database tables created successfully")
    except Exception as e:
        print(f"❌ Error creating tables: {e}")

async def populate_data(conn):
    """Populate tables with dummy data"""
    print("\n📊 Populating database with dummy data...")
    
    # Insert Organizations
    print("Adding organizations...")
    org_ids = []
    for org_data in ORGANIZATIONS:
        org_id = await conn.fetchval("""
            INSERT INTO organizations (name, domain, features) 
            VALUES ($1, $2, $3) 
            RETURNING id
        """, org_data["name"], org_data["domain"], json.dumps(org_data["features"]))
        org_ids.append(org_id)
        print(f"  ✓ {org_data['name']}")
    
    # Insert Users
    print("\nAdding users...")
    user_ids = []
    for i, user_data in enumerate(USERS_DATA):
        org_id = org_ids[i // 6]  # Distribute users across orgs
        
        # Generate external_user_id
        external_id = f"ext_{user_data['name'].lower().replace(' ', '_')}_{random.randint(1000, 9999)}"
        
        preferences = {
            "ai_personality": random.choice(["professional", "friendly", "concise"]),
            "notification_frequency": random.choice(["low", "moderate", "high"]),
            "topics_of_interest": random.sample(["career", "leadership", "technical_skills", "communication", "project_management"], k=random.randint(1, 3)),
            "mentoring_focus": random.sample(["skill_development", "career_advancement", "leadership_growth", "network_building"], k=random.randint(1, 2))
        }
        
        user_id = await conn.fetchval("""
            INSERT INTO users (external_user_id, organization_id, email, name, role, department, designation, bio, preferences, total_conversations)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            RETURNING id
        """, external_id, org_id, user_data["email"], user_data["name"], user_data["role"], 
            user_data["dept"], user_data["designation"], user_data["bio"], json.dumps(preferences), random.randint(0, 25))
        
        user_ids.append(user_id)
        print(f"  ✓ {user_data['name']} ({user_data['role']})")
    
    # Insert Documents
    print("\nAdding documents...")
    admin_users = [uid for i, uid in enumerate(user_ids) if USERS_DATA[i]["role"] == "admin"]
    
    for doc_data in DOCUMENTS_DATA:
        org_id = random.choice(org_ids)
        uploader = random.choice(admin_users)
        
        file_size = random.randint(50000, 5000000)  # 50KB to 5MB
        
        await conn.execute("""
            INSERT INTO documents (organization_id, uploaded_by, title, filename, file_path, file_size, mime_type, document_type, description, tags, embedding_status)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
        """, org_id, uploader, doc_data["title"], doc_data["filename"], 
            f"/documents/{org_id}/{doc_data['filename']}", file_size, "application/pdf", 
            doc_data["doc_type"], doc_data["description"], json.dumps(doc_data["tags"]), "completed")
        
        print(f"  ✓ {doc_data['title']}")
    
    # Insert Mentoring Goals
    print("\nAdding mentoring goals...")
    mentee_users = [uid for i, uid in enumerate(user_ids) if USERS_DATA[i]["role"] == "mentee"]
    
    for i, goal_data in enumerate(MENTORING_GOALS_DATA):
        user_id = mentee_users[i % len(mentee_users)]
        
        target_date = datetime.now() + timedelta(days=random.randint(30, 365))
        progress = random.randint(0, 85) if random.random() > 0.3 else random.randint(85, 100)
        status = "completed" if progress == 100 else ("active" if random.random() > 0.2 else "paused")
        
        await conn.execute("""
            INSERT INTO mentoring_goals (user_id, title, description, category, target_date, status, progress)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
        """, user_id, goal_data["title"], goal_data["description"], goal_data["category"], 
            target_date, status, progress)
        
        print(f"  ✓ {goal_data['title']}")
    
    # Insert Conversations
    print("\nAdding conversations...")
    conversation_ids = []
    
    for i, conv_data in enumerate(CONVERSATION_TOPICS):
        user_id = random.choice(user_ids)
        org_id = random.choice(org_ids)
        
        message_count = random.randint(2, 15)
        last_activity = datetime.now() - timedelta(days=random.randint(0, 30))
        
        conv_id = await conn.fetchval("""
            INSERT INTO conversations (user_id, organization_id, title, context_type, context_metadata, message_count, last_activity)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING id
        """, user_id, org_id, conv_data["title"], conv_data["context_type"], 
            json.dumps(conv_data["metadata"]), message_count, last_activity)
        
        conversation_ids.append((conv_id, user_id, message_count))
        print(f"  ✓ {conv_data['title']}")
    
    # Insert Messages
    print("\nAdding messages...")
    message_count = 0
    
    for conv_id, user_id, msg_count in conversation_ids:
        # Add user and AI message pairs
        for j in range(0, min(msg_count, len(SAMPLE_MESSAGES)), 2):
            # User message
            sample_msg = SAMPLE_MESSAGES[j // 2] if j // 2 < len(SAMPLE_MESSAGES) else SAMPLE_MESSAGES[0]
            
            user_msg_id = await conn.fetchval("""
                INSERT INTO messages (conversation_id, user_id, message_type, content)
                VALUES ($1, $2, 'user', $3)
                RETURNING id
            """, conv_id, user_id, sample_msg["user"])
            
            # AI response
            ai_confidence = random.uniform(0.75, 0.98)
            prompt_tokens = random.randint(50, 200)
            completion_tokens = random.randint(100, 500)
            
            await conn.execute("""
                INSERT INTO messages (conversation_id, user_id, message_type, content, ai_model, prompt_tokens, completion_tokens, confidence_score)
                VALUES ($1, $2, 'ai', $3, $4, $5, $6, $7)
            """, conv_id, user_id, sample_msg["ai"], "gpt-4", prompt_tokens, completion_tokens, ai_confidence)
            
            message_count += 2
    
    print(f"  ✓ Added {message_count} messages")
    
    # Insert some Feedback
    print("\nAdding feedback...")
    
    # Get some message IDs
    message_ids = await conn.fetch("SELECT id, user_id FROM messages WHERE message_type = 'ai' LIMIT 20")
    
    for msg in message_ids[:random.randint(8, 15)]:  # Random feedback on some messages
        feedback_type = random.choices(["thumbs_up", "thumbs_down"], weights=[80, 20])[0]
        accuracy_rating = random.randint(3, 5) if feedback_type == "thumbs_up" else random.randint(1, 3)
        
        comment = None
        if feedback_type == "thumbs_down" and random.random() > 0.5:
            comment = random.choice([
                "Response was too generic",
                "Didn't address my specific situation",
                "Would like more detailed examples",
                "Not relevant to my role level"
            ])
        
        await conn.execute("""
            INSERT INTO feedback (message_id, user_id, feedback_type, accuracy_rating, comment, context_helpful)
            VALUES ($1, $2, $3, $4, $5, $6)
        """, msg['id'], msg['user_id'], feedback_type, accuracy_rating, comment, feedback_type == "thumbs_up")
    
    print(f"  ✓ Added feedback records")
    
    # Insert System Config
    print("\nAdding system configuration...")
    
    system_configs = [
        {"key": "ai_model_primary", "value": {"model": "gpt-4", "temperature": 0.7, "max_tokens": 2000}, "description": "Primary AI model configuration"},
        {"key": "ai_model_fallback", "value": {"models": ["claude-3-sonnet", "cohere-command"]}, "description": "Fallback AI models"},
        {"key": "rate_limits", "value": {"daily_conversations": 50, "per_minute": 60}, "description": "Rate limiting configuration"},
        {"key": "feature_flags", "value": {"document_search": True, "mentor_recommendations": True, "analytics": True}, "description": "Global feature flags"}
    ]
    
    for config in system_configs:
        await conn.execute("""
            INSERT INTO system_config (key, value, description)
            VALUES ($1, $2, $3)
            ON CONFLICT (key) DO UPDATE SET value = $2, description = $3, updated_at = NOW()
        """, config["key"], json.dumps(config["value"]), config["description"])
    
    print("  ✓ System configuration added")

async def show_table_info(conn):
    """Show information about created tables and data"""
    print("\n📋 Database Summary")
    print("=" * 50)
    
    # Table counts
    tables = [
        "organizations", "users", "documents", "conversations", 
        "messages", "feedback", "mentoring_goals", "tasks", 
        "system_config", "audit_logs"
    ]
    
    print("\n📊 Table Data Counts:")
    for table in tables:
        try:
            count = await conn.fetchval(f"SELECT COUNT(*) FROM {table}")
            print(f"  {table.ljust(20)}: {count:,} records")
        except:
            print(f"  {table.ljust(20)}: Table not found")
    
    # Show sample data
    print("\n👥 Sample Users by Role:")
    users_by_role = await conn.fetch("""
        SELECT role, COUNT(*) as count, 
               ARRAY_AGG(name ORDER BY name) as names
        FROM users 
        GROUP BY role
    """)
    
    for row in users_by_role:
        print(f"  {row['role'].upper()}: {row['count']} users")
        for name in row['names'][:3]:  # Show first 3 names
            print(f"    • {name}")
        if len(row['names']) > 3:
            print(f"    ... and {len(row['names']) - 3} more")
    
    print("\n🏢 Organizations:")
    orgs = await conn.fetch("SELECT name, domain, (features->>'ai_buddy_enabled')::boolean as ai_enabled FROM organizations")
    for org in orgs:
        status = "✅" if org['ai_enabled'] else "❌"
        print(f"  {status} {org['name']} ({org['domain']})")
    
    print("\n💬 Recent Conversations:")
    recent_convs = await conn.fetch("""
        SELECT c.title, u.name, c.message_count, c.last_activity 
        FROM conversations c
        JOIN users u ON c.user_id = u.id
        ORDER BY c.last_activity DESC
        LIMIT 5
    """)
    
    for conv in recent_convs:
        days_ago = (datetime.now(conv['last_activity'].tzinfo) - conv['last_activity']).days
        print(f"  • {conv['title']} - {conv['name']} ({conv['message_count']} msgs, {days_ago} days ago)")
    
    print("\n📈 Usage Statistics:")
    stats = await conn.fetchrow("""
        SELECT 
            (SELECT AVG(total_conversations) FROM users WHERE total_conversations > 0) as avg_conversations,
            (SELECT COUNT(*) FROM feedback WHERE feedback_type = 'thumbs_up') as positive_feedback,
            (SELECT COUNT(*) FROM feedback WHERE feedback_type = 'thumbs_down') as negative_feedback,
            (SELECT COUNT(*) FROM documents WHERE embedding_status = 'completed') as processed_docs
    """)
    
    total_feedback = stats['positive_feedback'] + stats['negative_feedback']
    satisfaction_rate = (stats['positive_feedback'] / total_feedback * 100) if total_feedback > 0 else 0
    
    print(f"  Average conversations per user: {stats['avg_conversations']:.1f}")
    print(f"  User satisfaction rate: {satisfaction_rate:.1f}%")
    print(f"  Documents processed: {stats['processed_docs']}")

async def main():
    """Main function to set up database and populate data"""
    print("🚀 AI Mentor Buddy Database Setup")
    print("=" * 40)
    
    conn = await create_connection()
    if not conn:
        return
    
    try:
        await create_tables(conn)
        await populate_data(conn)
        await show_table_info(conn)
        
        print("\n🎉 Database setup completed successfully!")
        print("\n🔗 You can now:")
        print("  • Connect to database: postgresql://postgres:postgres@localhost:5432/ai_mentor_buddy")
        print("  • Run the demo with realistic data: python3 minimal_demo.py")
        print("  • View data in any PostgreSQL client")
        
    except Exception as e:
        print(f"\n❌ Error during setup: {e}")
    finally:
        await conn.close()

if __name__ == "__main__":
    asyncio.run(main())
