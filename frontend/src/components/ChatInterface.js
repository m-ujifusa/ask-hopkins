import React, { useState, useRef, useEffect, useCallback } from 'react';
import { useChatMessages } from '../hooks';
import { MessageBubble, LoadingSpinner, PDFViewer } from './common';
import { BRANDING, QUICK_EXAMPLES } from '../config/constants';

const RaspberryIcon = () => (
  <img
    src="/Raspberry.png"
    alt="Hopkins Raspberry"
    className="w-20 h-20 mx-auto mb-4"
  />
);

const TabBar = ({ activeTab, onTabChange, hasSource, sourceFilename }) => (
  <div className="flex border-b border-neutral-200 bg-neutral-50">
    <button
      onClick={() => onTabChange('chat')}
      className={`flex items-center gap-2 px-4 py-3 text-sm font-medium transition-colors border-b-2 -mb-px ${
        activeTab === 'chat'
          ? 'text-hopkins-600 border-hopkins-500 bg-white'
          : 'text-neutral-500 border-transparent hover:text-neutral-700 hover:bg-neutral-100'
      }`}
    >
      <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
        <path fillRule="evenodd" d="M18 10c0 3.866-3.582 7-8 7a8.841 8.841 0 01-4.083-.98L2 17l1.338-3.123C2.493 12.767 2 11.434 2 10c0-3.866 3.582-7 8-7s8 3.134 8 7zM7 9H5v2h2V9zm8 0h-2v2h2V9zM9 9h2v2H9V9z" clipRule="evenodd" />
      </svg>
      Chat
    </button>
    {hasSource && (
      <button
        onClick={() => onTabChange('source')}
        className={`flex items-center gap-2 px-4 py-3 text-sm font-medium transition-colors border-b-2 -mb-px ${
          activeTab === 'source'
            ? 'text-hopkins-600 border-hopkins-500 bg-white'
            : 'text-neutral-500 border-transparent hover:text-neutral-700 hover:bg-neutral-100'
        }`}
      >
        <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
          <path fillRule="evenodd" d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4z" clipRule="evenodd" />
        </svg>
        <span className="hidden sm:inline">Source:</span>
        <span className="max-w-[150px] truncate">{sourceFilename}</span>
      </button>
    )}
  </div>
);

const NewChatButton = ({ onNewChat }) => (
  <div className="flex justify-end p-3 border-b border-neutral-200">
    <button
      onClick={onNewChat}
      className="px-4 py-2 bg-neutral-100 hover:bg-neutral-200 text-neutral-700 rounded-lg transition-colors flex items-center gap-2 text-sm"
      title="Start a new conversation"
    >
      <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
        <path fillRule="evenodd" d="M10 3a1 1 0 011 1v5h5a1 1 0 110 2h-5v5a1 1 0 11-2 0v-5H4a1 1 0 110-2h5V4a1 1 0 011-1z" clipRule="evenodd" />
      </svg>
      <span>New Chat</span>
    </button>
  </div>
);

const ThinkingIndicator = () => (
  <div className="w-full py-4 sm:py-6">
    <div className="max-w-3xl mx-auto px-4 sm:px-6">
      <div className="bg-neutral-100 px-6 py-4 rounded-lg flex gap-3 items-center">
        <LoadingSpinner size="sm" />
        <span className="text-neutral-600">Thinking...</span>
      </div>
    </div>
  </div>
);

const QuickExampleChips = ({ onQuestionClick }) => (
  <div className="flex flex-wrap justify-center gap-2 mt-6 fade-in-up" style={{ animationDelay: '0.2s' }}>
    {QUICK_EXAMPLES.map((example, index) => (
      <button
        key={index}
        onClick={() => onQuestionClick(example.question)}
        className="px-3 py-1.5 text-sm bg-white border border-hopkins-200 text-hopkins-700 rounded-full
                   hover:bg-hopkins-50 hover:border-hopkins-400 hover:shadow-sm
                   transition-all duration-200 ease-out"
      >
        {example.label}
      </button>
    ))}
  </div>
);

const EmptyState = ({ inputValue, onInputChange, onSubmit, isLoading, onQuestionClick }) => (
  <div className="flex-1 flex items-center justify-center p-6">
    <div className="w-full max-w-2xl text-center fade-in-up">
      <RaspberryIcon />

      <h2 className="text-2xl font-semibold text-neutral-800 mb-2">
        {BRANDING.TAGLINE}
      </h2>
      <p className="text-neutral-500 mb-8">
        Get instant answers from Hopkins city documents, plans, and ordinances
      </p>

      {/* Prominent centered input */}
      <form onSubmit={onSubmit} className="relative">
        <input
          type="text"
          value={inputValue}
          onChange={(e) => onInputChange(e.target.value)}
          placeholder="Ask a question..."
          className="w-full text-lg px-6 py-4 pr-14 border-2 border-neutral-200 rounded-2xl
                     focus:outline-none focus:ring-2 focus:ring-hopkins-400 focus:border-transparent
                     shadow-sm hover:shadow-md transition-shadow duration-200"
          disabled={isLoading}
          autoFocus
        />
        <button
          type="submit"
          disabled={isLoading || !inputValue.trim()}
          className="absolute right-3 top-1/2 -translate-y-1/2 p-2 bg-hopkins-400 text-white rounded-xl
                     hover:bg-hopkins-500 disabled:opacity-40 disabled:cursor-not-allowed
                     transition-colors duration-200"
          aria-label="Send"
        >
          <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" viewBox="0 0 20 20" fill="currentColor">
            <path fillRule="evenodd" d="M10.293 3.293a1 1 0 011.414 0l6 6a1 1 0 010 1.414l-6 6a1 1 0 01-1.414-1.414L14.586 11H3a1 1 0 110-2h11.586l-4.293-4.293a1 1 0 010-1.414z" clipRule="evenodd" />
          </svg>
        </button>
      </form>

      {/* Keyboard hint */}
      <p className="text-xs text-neutral-400 mt-3 fade-in-up" style={{ animationDelay: '0.1s' }}>
        Press <kbd className="px-1.5 py-0.5 bg-neutral-100 border border-neutral-200 rounded text-neutral-500">Enter</kbd> to send
      </p>

      {/* Quick example chips */}
      <QuickExampleChips onQuestionClick={onQuestionClick} />
    </div>
  </div>
);

const ChatInput = ({ value, onChange, onSubmit, isDisabled }) => (
  <div className="border-t border-neutral-200 bg-white p-4 sm:p-6">
    <form className="max-w-3xl mx-auto" onSubmit={onSubmit}>
      <div className="flex gap-2 sm:gap-3">
        <input
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder="Ask a follow-up question..."
          className="flex-1 text-base px-4 py-3 border border-neutral-300 rounded-xl
                     focus:outline-none focus:ring-2 focus:ring-hopkins-400 focus:border-transparent
                     transition-shadow duration-200"
          disabled={isDisabled}
        />
        <button
          type="submit"
          disabled={isDisabled || !value.trim()}
          className="px-4 sm:px-6 py-3 bg-hopkins-400 text-white rounded-xl
                     hover:bg-hopkins-500 disabled:opacity-50 disabled:cursor-not-allowed
                     transition-colors duration-200"
        >
          <span className="hidden sm:inline">Send</span>
          <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 sm:hidden" viewBox="0 0 20 20" fill="currentColor">
            <path fillRule="evenodd" d="M10.293 3.293a1 1 0 011.414 0l6 6a1 1 0 010 1.414l-6 6a1 1 0 01-1.414-1.414L14.586 11H3a1 1 0 110-2h11.586l-4.293-4.293a1 1 0 010-1.414z" clipRule="evenodd" />
          </svg>
        </button>
      </div>
    </form>
  </div>
);

const ChatInterface = () => {
  const [inputValue, setInputValue] = useState('');
  const [activeTab, setActiveTab] = useState('chat');
  const [currentSource, setCurrentSource] = useState(null);
  const messagesEndRef = useRef(null);
  const lastMessageRef = useRef(null);
  const prevMessagesLengthRef = useRef(0);
  const { messages, isLoading, sendQuery, clearMessages } = useChatMessages();

  const handleCitationClick = useCallback((citation) => {
    setCurrentSource({
      pdfUrl: citation.pdfUrl,
      pageNumber: citation.pageNumber,
      previewText: citation.preview,
      filename: citation.filename,
    });
    setActiveTab('source');
  }, []);

  const handleTabChange = useCallback((tab) => {
    setActiveTab(tab);
  }, []);

  useEffect(() => {
    const prevLength = prevMessagesLengthRef.current;
    const currentLength = messages.length;

    if (currentLength > prevLength && currentLength > 0) {
      // New message was added
      const lastMessage = messages[currentLength - 1];

      if (lastMessage.type === 'user') {
        // User sent a message - scroll to bottom to show their message
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
      } else {
        // Assistant responded - scroll to show the beginning of the response
        // Small delay to ensure DOM is updated
        setTimeout(() => {
          lastMessageRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }, 100);
      }
    }

    prevMessagesLengthRef.current = currentLength;
  }, [messages]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!inputValue.trim() || isLoading) return;

    sendQuery(inputValue);
    setInputValue('');
    // Switch back to chat tab when sending a new message
    setActiveTab('chat');
  };

  const handleExampleQuestion = (question) => {
    sendQuery(question);
  };

  const handleNewChat = () => {
    clearMessages();
    setInputValue('');
    setCurrentSource(null);
    setActiveTab('chat');
  };

  const hasMessages = messages.length > 0;
  const hasSource = currentSource !== null;

  return (
    <div className="bg-white rounded-xl shadow-sm border border-neutral-200 flex flex-col h-[calc(100vh-120px)]">
      {/* Tab bar - only show when there are messages */}
      {hasMessages && (
        <TabBar
          activeTab={activeTab}
          onTabChange={handleTabChange}
          hasSource={hasSource}
          sourceFilename={currentSource?.filename}
        />
      )}

      {/* New Chat button - show in chat tab header */}
      {hasMessages && activeTab === 'chat' && (
        <NewChatButton onNewChat={handleNewChat} />
      )}

      {/* Content area */}
      {!hasMessages && !isLoading ? (
        <EmptyState
          inputValue={inputValue}
          onInputChange={setInputValue}
          onSubmit={handleSubmit}
          isLoading={isLoading}
          onQuestionClick={handleExampleQuestion}
        />
      ) : activeTab === 'chat' ? (
        <>
          <div className="flex-1 overflow-y-auto chat-container">
            {messages.map((message, index) => (
              <div
                key={message.id}
                ref={index === messages.length - 1 ? lastMessageRef : null}
              >
                <MessageBubble
                  message={message}
                  onCitationClick={handleCitationClick}
                />
              </div>
            ))}

            {isLoading && <ThinkingIndicator />}

            <div ref={messagesEndRef} />
          </div>

          <ChatInput
            value={inputValue}
            onChange={setInputValue}
            onSubmit={handleSubmit}
            isDisabled={isLoading}
          />
        </>
      ) : (
        /* Source tab - full-width PDF viewer */
        <div className="flex-1 min-h-0 overflow-hidden flex flex-col">
          {currentSource && (
            <PDFViewer
              pdfUrl={currentSource.pdfUrl}
              pageNumber={currentSource.pageNumber}
              previewText={currentSource.previewText}
              filename={currentSource.filename}
            />
          )}
        </div>
      )}
    </div>
  );
};

export default ChatInterface;
