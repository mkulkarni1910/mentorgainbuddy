/**
 * AI Buddy State Management with Zustand
 * 
 * Centralized state management for the AI Mentor Buddy widget
 */

import { create } from 'zustand';
import { devtools, persist } from 'zustand/middleware';
import { 
  WidgetConfig, 
  UserRole, 
  SessionData, 
  ChatState, 
  WidgetState, 
  Conversation, 
  Message 
} from '../types/widget';
import { v4 as uuidv4 } from 'uuid';

interface AIBuddyStore extends WidgetState, ChatState {
  // Widget Config Actions
  setWidgetConfig: (config: Partial<WidgetConfig>) => void;
  setUserContext: (user: UserRole) => void;
  
  // Session Management
  initializeSession: () => Promise<void>;
  clearSession: () => void;
  updateLastInteraction: () => void;
  
  // Chat Actions
  setActiveConversation: (conversationId: string | null) => void;
  addConversation: (conversation: Conversation) => void;
  addMessage: (conversationId: string, message: Omit<Message, 'id' | 'timestamp'>) => void;
  updateMessage: (conversationId: string, messageId: string, updates: Partial<Message>) => void;
  setTyping: (isTyping: boolean) => void;
  setLoading: (isLoading: boolean) => void;
  setError: (error: string | null) => void;
  
  // Conversation Management
  startNewConversation: () => string;
  endConversation: (conversationId: string) => void;
  clearConversations: () => void;
}

export const useAIBuddyStore = create<AIBuddyStore>()(
  devtools(
    persist(
      (set, get) => ({
        // Initial Widget State
        config: null,
        userContext: null,
        sessionData: null,
        isSessionInitialized: false,
        lastInteraction: null,
        
        // Initial Chat State
        conversations: [],
        activeConversationId: null,
        isLoading: false,
        isTyping: false,
        error: null,
        
        // Widget Config Actions
        setWidgetConfig: (config) => set((state) => ({
          config: state.config ? { ...state.config, ...config } : config as WidgetConfig,
        })),
        
        setUserContext: (user) => set({ userContext: user }),
        
        // Session Management
        initializeSession: async () => {
          const { userContext } = get();
          
          if (!userContext) {
            set({ error: 'User context required for session initialization' });
            return;
          }
          
          try {
            set({ isLoading: true, error: null });
            
            // TODO: Replace with actual API call
            const mockSessionData: SessionData = {
              sessionId: uuidv4(),
              welcomeMessage: `Hi ${userContext.name}! I'm your AI mentor assistant. How can I help you today?`,
              quickActions: [
                { id: 'find_mentor', label: 'Find a mentor', category: 'mentee' },
                { id: 'career_advice', label: 'Career guidance', category: 'general' },
                { id: 'goal_setting', label: 'Set goals', category: 'general' },
                { id: 'hr_policies', label: 'HR policies', category: 'general' },
              ],
              userPreferences: {
                ai_personality: 'professional',
                topics_of_interest: [],
                mentoring_focus: []
              }
            };
            
            // Simulate API delay
            await new Promise(resolve => setTimeout(resolve, 1000));
            
            set({ 
              sessionData: mockSessionData,
              isSessionInitialized: true,
              lastInteraction: new Date(),
              isLoading: false 
            });
            
            // Start initial conversation
            const conversationId = get().startNewConversation();
            get().addMessage(conversationId, {
              content: mockSessionData.welcomeMessage,
              type: 'ai'
            });
            
          } catch (error) {
            set({ 
              error: 'Failed to initialize session', 
              isLoading: false 
            });
          }
        },
        
        clearSession: () => set({
          sessionData: null,
          isSessionInitialized: false,
          conversations: [],
          activeConversationId: null,
          error: null
        }),
        
        updateLastInteraction: () => set({ lastInteraction: new Date() }),
        
        // Chat Actions
        setActiveConversation: (conversationId) => set({ activeConversationId: conversationId }),
        
        addConversation: (conversation) => set((state) => ({
          conversations: [...state.conversations, conversation]
        })),
        
        addMessage: (conversationId, message) => set((state) => {
          const newMessage: Message = {
            ...message,
            id: uuidv4(),
            timestamp: new Date()
          };
          
          const conversations = state.conversations.map(conv => {
            if (conv.id === conversationId) {
              return {
                ...conv,
                messages: [...conv.messages, newMessage],
                messageCount: conv.messageCount + 1,
                lastActivity: new Date()
              };
            }
            return conv;
          });
          
          return { conversations };
        }),
        
        updateMessage: (conversationId, messageId, updates) => set((state) => {
          const conversations = state.conversations.map(conv => {
            if (conv.id === conversationId) {
              const messages = conv.messages.map(msg => {
                if (msg.id === messageId) {
                  return { ...msg, ...updates };
                }
                return msg;
              });
              return { ...conv, messages };
            }
            return conv;
          });
          
          return { conversations };
        }),
        
        setTyping: (isTyping) => set({ isTyping }),
        setLoading: (isLoading) => set({ isLoading }),
        setError: (error) => set({ error }),
        
        // Conversation Management
        startNewConversation: () => {
          const conversationId = uuidv4();
          const newConversation: Conversation = {
            id: conversationId,
            status: 'active',
            messages: [],
            lastActivity: new Date(),
            messageCount: 0
          };
          
          set((state) => ({
            conversations: [...state.conversations, newConversation],
            activeConversationId: conversationId
          }));
          
          return conversationId;
        },
        
        endConversation: (conversationId) => set((state) => {
          const conversations = state.conversations.map(conv => {
            if (conv.id === conversationId) {
              return { ...conv, status: 'ended' as const };
            }
            return conv;
          });
          
          return { 
            conversations,
            activeConversationId: state.activeConversationId === conversationId 
              ? null 
              : state.activeConversationId
          };
        }),
        
        clearConversations: () => set({
          conversations: [],
          activeConversationId: null
        }),
      }),
      {
        name: 'ai-buddy-storage',
        partialize: (state) => ({
          // Only persist essential data
          userContext: state.userContext,
          isSessionInitialized: state.isSessionInitialized,
          conversations: state.conversations.slice(-5), // Keep only last 5 conversations
        }),
      }
    ),
    {
      name: 'ai-buddy-store',
    }
  )
);

// Computed selectors
export const useActiveConversation = () => {
  return useAIBuddyStore((state) => 
    state.conversations.find(conv => conv.id === state.activeConversationId)
  );
};

export const useQuickActions = () => {
  return useAIBuddyStore((state) => {
    const userRole = state.userContext?.role;
    const actions = state.sessionData?.quickActions || [];
    
    // Filter actions based on user role
    return actions.filter(action => 
      action.category === 'general' || 
      action.category === userRole ||
      (userRole === 'mentor_mentee' && (action.category === 'mentor' || action.category === 'mentee'))
    );
  });
};
