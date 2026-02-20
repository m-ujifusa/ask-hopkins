// Branding Configuration
export const BRANDING = {
  APP_NAME: 'Ask Hopkins',
  TAGLINE: 'Ask questions about Hopkins city documents',
  CITY_NAME: 'Hopkins',
  PLAN_NAME: 'Hopkins 2040 Comprehensive Plan',
};

// Example Questions organized by document type
export const EXAMPLE_QUESTIONS = [
  {
    category: "Comprehensive Plan",
    icon: "📋",
    description: "Hopkins 2040 vision, goals, and policies",
    questions: [
      "What are the key land use priorities in Hopkins 2040?",
      "What improvements are planned for bike infrastructure?",
      "How does the plan address housing affordability?"
    ]
  },
  {
    category: "Development Code",
    icon: "🏗️",
    description: "Zoning regulations and building requirements",
    questions: [
      "What are the setback requirements for N2-A zone?",
      "What is the minimum lot area for residential zones?",
      "What building types are allowed in mixed-use zones?"
    ]
  },
  {
    category: "Code of Ordinances",
    icon: "⚖️",
    description: "City laws, licenses, and regulations",
    questions: [
      "What are the requirements for rental housing licenses?",
      "What are the noise ordinance regulations?",
      "What are the rules for alcohol sales licenses?"
    ]
  }
];

// API Configuration
export const API_CONFIG = {
  BASE_URL: process.env.REACT_APP_API_URL || '/api',
  INGESTION_URL: process.env.REACT_APP_INGESTION_URL || '/ingest',
  DEFAULT_MAX_CHUNKS: 5,
};

// File Upload Configuration
export const UPLOAD_CONFIG = {
  ALLOWED_EXTENSIONS: ['.pdf', '.docx', '.txt', '.html', '.htm'],
  MAX_FILE_SIZE_MB: 20,
  MAX_FILE_SIZE_BYTES: 20 * 1024 * 1024,
};

// UI Configuration
export const UI_CONFIG = {
  MESSAGE_PREVIEW_LENGTH: 200,
};

// Quick example chips for the empty state
export const QUICK_EXAMPLES = [
  { label: "Land use priorities", question: "What are the key land use priorities in Hopkins 2040?" },
  { label: "Bike infrastructure", question: "What improvements are planned for bike infrastructure?" },
  { label: "Housing affordability", question: "How does the plan address housing affordability?" },
  { label: "Zoning setbacks", question: "What are the setback requirements for N2-A zone?" },
  { label: "Noise ordinances", question: "What are the noise ordinance regulations?" },
  { label: "Rental licenses", question: "What are the requirements for rental housing licenses?" },
];

// Tab identifiers
export const TABS = {
  CHAT: 'chat',
  UPLOAD: 'upload',
  DOCUMENTS: 'documents',
};

// Message types
export const MESSAGE_TYPES = {
  USER: 'user',
  ASSISTANT: 'assistant',
  ERROR: 'error',
};
