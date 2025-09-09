/**
 * AI Mentor Buddy Widget
 * 
 * Main CTA component that can be embedded in mentor-mentee platforms.
 * Provides a floating chat interface with AI assistance capabilities.
 */

import React, { useState, useEffect } from 'react';
import {
  Fab,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Box,
  Typography,
  IconButton,
  Slide,
  Paper,
  useTheme,
  Badge,
} from '@mui/material';
import {
  SmartToy as AIIcon,
  Close as CloseIcon,
  Minimize as MinimizeIcon,
  OpenInFull as ExpandIcon,
} from '@mui/icons-material';
import { TransitionProps } from '@mui/material/transitions';
import { motion, AnimatePresence } from 'framer-motion';

import ChatInterface from './ChatInterface';
import QuickActions from './QuickActions';
import { useAIBuddyStore } from '../store/aiBuddyStore';
import { WidgetConfig } from '../types/widget';

const Transition = React.forwardRef<unknown, TransitionProps & { children: React.ReactElement }>(
  function Transition(props, ref) {
    return <Slide direction="up" ref={ref} {...props} />;
  }
);

interface AIMentorBuddyWidgetProps {
  /** Configuration from the main platform */
  config?: Partial<WidgetConfig>;
  /** User information passed from the main platform */
  userContext?: {
    userId: string;
    role: 'mentor' | 'mentee' | 'admin';
    orgId: string;
    [key: string]: any;
  };
  /** Callback for when user interacts with the widget */
  onInteraction?: (eventType: string, data: any) => void;
}

const AIMentorBuddyWidget: React.FC<AIMentorBuddyWidgetProps> = ({
  config = {},
  userContext,
  onInteraction,
}) => {
  const theme = useTheme();
  const [open, setOpen] = useState(false);
  const [minimized, setMinimized] = useState(false);
  const [hasNewMessage, setHasNewMessage] = useState(false);
  
  const {
    widgetConfig,
    setWidgetConfig,
    setUserContext,
    initializeSession,
    isSessionInitialized,
  } = useAIBuddyStore();

  // Initialize widget with configuration and user context
  useEffect(() => {
    if (config) {
      setWidgetConfig({
        ...widgetConfig,
        ...config,
      });
    }
    
    if (userContext) {
      setUserContext(userContext);
      if (!isSessionInitialized) {
        initializeSession();
      }
    }
  }, [config, userContext, setWidgetConfig, setUserContext, initializeSession, isSessionInitialized]);

  const handleToggleChat = () => {
    const newOpen = !open;
    setOpen(newOpen);
    
    if (newOpen) {
      setHasNewMessage(false);
      setMinimized(false);
      onInteraction?.('widget_opened', { timestamp: new Date().toISOString() });
    } else {
      onInteraction?.('widget_closed', { timestamp: new Date().toISOString() });
    }
  };

  const handleMinimize = () => {
    setMinimized(true);
    onInteraction?.('widget_minimized', { timestamp: new Date().toISOString() });
  };

  const handleClose = () => {
    setOpen(false);
    setMinimized(false);
    onInteraction?.('widget_closed', { timestamp: new Date().toISOString() });
  };

  const handleNewMessage = () => {
    if (!open) {
      setHasNewMessage(true);
    }
  };

  // Floating Action Button for the CTA
  const FloatingButton = () => (
    <motion.div
      initial={{ scale: 0, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      transition={{ 
        type: "spring",
        stiffness: 260,
        damping: 20,
        delay: 0.5 
      }}
      style={{
        position: 'fixed',
        bottom: widgetConfig.position?.bottom || '20px',
        right: widgetConfig.position?.right || '20px',
        zIndex: 9999,
      }}
    >
      <Badge
        color="primary"
        variant="dot"
        invisible={!hasNewMessage}
        overlap="circular"
      >
        <Fab
          color="primary"
          aria-label="AI Mentor Assistant"
          onClick={handleToggleChat}
          sx={{
            width: widgetConfig.position?.width || '60px',
            height: widgetConfig.position?.height || '60px',
            background: `linear-gradient(45deg, ${
              widgetConfig.theme?.primary_color || theme.palette.primary.main
            }, ${
              widgetConfig.theme?.secondary_color || theme.palette.secondary.main
            })`,
            '&:hover': {
              transform: 'scale(1.1)',
              transition: 'transform 0.2s ease-in-out',
            },
          }}
        >
          <motion.div
            animate={{ rotate: open ? 180 : 0 }}
            transition={{ duration: 0.3 }}
          >
            <AIIcon fontSize="large" />
          </motion.div>
        </Fab>
      </Badge>
    </motion.div>
  );

  // Chat Dialog
  const ChatDialog = () => (
    <Dialog
      open={open}
      TransitionComponent={Transition}
      maxWidth={false}
      PaperProps={{
        sx: {
          position: 'fixed',
          bottom: 20,
          right: 20,
          top: minimized ? 'auto' : 80,
          left: 'auto',
          width: minimized ? '300px' : (widgetConfig.position?.expanded_width || '400px'),
          height: minimized ? '60px' : (widgetConfig.position?.expanded_height || '600px'),
          margin: 0,
          borderRadius: widgetConfig.theme?.border_radius || '12px',
          transition: theme.transitions.create(['width', 'height'], {
            duration: theme.transitions.duration.short,
          }),
        },
      }}
      BackdropProps={{ style: { backgroundColor: 'transparent' } }}
      hideBackdrop
    >
      <DialogTitle
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          pb: 1,
          background: `linear-gradient(135deg, ${
            widgetConfig.theme?.primary_color || theme.palette.primary.main
          }20, ${
            widgetConfig.theme?.secondary_color || theme.palette.secondary.main
          }10)`,
        }}
      >
        <Box display="flex" alignItems="center" gap={1}>
          <AIIcon color="primary" />
          <Box>
            <Typography variant="subtitle1" fontWeight={600}>
              {widgetConfig.title || 'AI Mentor Assistant'}
            </Typography>
            {!minimized && (
              <Typography variant="caption" color="text.secondary">
                {widgetConfig.subtitle || 'How can I help you today?'}
              </Typography>
            )}
          </Box>
        </Box>
        
        <Box>
          <IconButton size="small" onClick={handleMinimize} sx={{ mr: 0.5 }}>
            {minimized ? <ExpandIcon /> : <MinimizeIcon />}
          </IconButton>
          <IconButton size="small" onClick={handleClose}>
            <CloseIcon />
          </IconButton>
        </Box>
      </DialogTitle>

      <AnimatePresence mode="wait">
        {!minimized && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.3 }}
          >
            <DialogContent sx={{ p: 0, height: '100%', display: 'flex', flexDirection: 'column' }}>
              <QuickActions />
              <ChatInterface onNewMessage={handleNewMessage} />
            </DialogContent>
          </motion.div>
        )}
      </AnimatePresence>
    </Dialog>
  );

  return (
    <>
      <FloatingButton />
      <ChatDialog />
    </>
  );
};

export default AIMentorBuddyWidget;
