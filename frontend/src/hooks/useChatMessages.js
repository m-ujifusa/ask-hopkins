import { useState, useCallback } from 'react';
import { queryService } from '../services/api';
import { MESSAGE_TYPES } from '../config/constants';

const createMessage = (type, content, extras = {}) => ({
  id: Date.now() + Math.random(),
  type,
  content,
  timestamp: new Date(),
  ...extras,
});

const useChatMessages = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);

  const addMessage = useCallback((type, content, extras = {}) => {
    const message = createMessage(type, content, extras);
    setMessages((prev) => [...prev, message]);
    return message;
  }, []);

  const sendQuery = useCallback(async (question) => {
    if (!question.trim() || isLoading) return;

    // Add user message
    addMessage(MESSAGE_TYPES.USER, question);
    setIsLoading(true);

    try {
      const response = await queryService.query(question);
      addMessage(MESSAGE_TYPES.ASSISTANT, response.answer, {
        sources: response.sources,
      });
    } catch (error) {
      console.error('Error querying:', error);
      addMessage(
        MESSAGE_TYPES.ERROR,
        'Sorry, I encountered an error while processing your question. Please try again.'
      );
    } finally {
      setIsLoading(false);
    }
  }, [isLoading, addMessage]);

  const clearMessages = useCallback(() => {
    setMessages([]);
  }, []);

  return {
    messages,
    isLoading,
    sendQuery,
    clearMessages,
  };
};

export default useChatMessages;
