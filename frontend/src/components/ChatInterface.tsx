/**
 * Chat Interface Component
 * 
 * Main chat component for AI conversations
 */

import React from 'react';
import { Box, Typography } from '@mui/material';

interface ChatInterfaceProps {
  onNewMessage?: () => void;
}

const ChatInterface: React.FC<ChatInterfaceProps> = ({ onNewMessage }) => {
  return (
    <Box sx={{ p: 2, height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <Typography variant="body2" color="text.secondary">
        Chat Interface - To be implemented
      </Typography>
    </Box>
  );
};

export default ChatInterface;
