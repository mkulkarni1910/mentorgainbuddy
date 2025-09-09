import React from 'react';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import AIMentorBuddyWidget from './components/AIMentorBuddyWidget';

// Create theme for the widget
const theme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: '#2563eb',
    },
    secondary: {
      main: '#64748b',
    },
  },
  typography: {
    fontFamily: 'Inter, system-ui, sans-serif',
  },
  shape: {
    borderRadius: 8,
  },
});

// Demo configuration for development
const demoConfig = {
  widget_id: 'ai-mentor-buddy-demo',
  title: 'AI Mentor Assistant',
  subtitle: 'Get instant help with mentoring questions',
  theme: {
    primary_color: '#2563eb',
    secondary_color: '#64748b',
    border_radius: '8px',
    font_family: 'Inter, system-ui, sans-serif',
  },
  position: {
    bottom: '20px',
    right: '20px',
    width: '60px',
    height: '60px',
    expanded_width: '400px',
    expanded_height: '600px',
  },
  features: {
    mentor_recommendations: true,
    document_search: true,
    goal_tracking: true,
    quick_responses: true,
  },
};

const demoUserContext = {
  userId: 'demo-user-123',
  role: 'mentee' as const,
  orgId: 'demo-org-456',
  name: 'Demo User',
  email: 'demo@example.com',
  department: 'Engineering',
  designation: 'Software Developer',
};

function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <div className="App">
        <header style={{ padding: '20px', textAlign: 'center' }}>
          <h1>AI Mentor Buddy - Demo</h1>
          <p>This is a demo of the AI Mentor Buddy widget that can be embedded in mentor-mentee platforms.</p>
          <p>Look for the floating AI assistant button in the bottom-right corner!</p>
        </header>
        
        <AIMentorBuddyWidget 
          config={demoConfig}
          userContext={demoUserContext}
          onInteraction={(eventType, data) => {
            console.log('Widget interaction:', eventType, data);
          }}
        />
      </div>
    </ThemeProvider>
  );
}

export default App;
