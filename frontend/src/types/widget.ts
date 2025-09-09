/**
 * Type definitions for AI Mentor Buddy Widget
 */

export interface WidgetConfig {
  widget_id: string;
  title: string;
  subtitle: string;
  theme: {
    primary_color: string;
    secondary_color: string;
    border_radius: string;
    font_family: string;
  };
  position: {
    bottom: string;
    right: string;
    width: string;
    height: string;
    expanded_width: string;
    expanded_height: string;
  };
  features: {
    mentor_recommendations: boolean;
    document_search: boolean;
    goal_tracking: boolean;
    quick_responses: boolean;
  };
}

export interface UserRole {
  role: 'mentor' | 'mentee' | 'admin' | 'mentor_mentee';
  userId: string;
  orgId: string;
  name: string;
  email: string;
  department?: string;
  designation?: string;
}

export interface Message {
  id: string;
  content: string;
  type: 'user' | 'ai' | 'system';
  timestamp: Date;
  isTyping?: boolean;
  referencedDocuments?: string[];
  referencedProfiles?: string[];
  feedback?: MessageFeedback;
}

export interface MessageFeedback {
  type: 'thumbs_up' | 'thumbs_down';
  comment?: string;
  timestamp: Date;
}

export interface Conversation {
  id: string;
  title?: string;
  status: 'active' | 'paused' | 'ended';
  messages: Message[];
  contextType?: string;
  lastActivity: Date;
  messageCount: number;
}

export interface QuickAction {
  id: string;
  label: string;
  icon?: string;
  description?: string;
  category: 'mentor' | 'mentee' | 'general' | 'admin';
}

export interface MentorProfile {
  id: string;
  name: string;
  department: string;
  designation: string;
  bio?: string;
  linkedinProfile?: string;
  expertise: string[];
  availability: 'available' | 'busy' | 'away';
  matchScore?: number;
}

export interface Document {
  id: string;
  title: string;
  type: 'hr_policy' | 'training_material' | 'culture_guide' | 'other';
  description?: string;
  tags: string[];
  uploadedAt: Date;
  isPublic: boolean;
}

export interface SessionData {
  sessionId: string;
  welcomeMessage: string;
  quickActions: QuickAction[];
  userPreferences?: {
    ai_personality: 'professional' | 'friendly' | 'casual';
    topics_of_interest: string[];
    mentoring_focus: string[];
  };
}

export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  message?: string;
  error?: string;
}

export interface ChatState {
  conversations: Conversation[];
  activeConversationId: string | null;
  isLoading: boolean;
  isTyping: boolean;
  error: string | null;
}

export interface WidgetState {
  config: WidgetConfig | null;
  userContext: UserRole | null;
  sessionData: SessionData | null;
  isSessionInitialized: boolean;
  lastInteraction: Date | null;
}

// Event types for widget interactions
export type WidgetEventType = 
  | 'widget_opened'
  | 'widget_closed' 
  | 'widget_minimized'
  | 'message_sent'
  | 'feedback_given'
  | 'quick_action_clicked'
  | 'mentor_recommended'
  | 'document_accessed';

export interface WidgetEvent {
  type: WidgetEventType;
  timestamp: string;
  data?: Record<string, any>;
}
