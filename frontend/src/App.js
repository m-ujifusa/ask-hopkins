import React from 'react';
import ChatInterface from './components/ChatInterface';
import { BRANDING } from './config/constants';

function App() {
  return (
    <div className="min-h-screen bg-neutral-50">
      <header className="bg-raspberry-500 shadow-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-center items-center py-3 sm:py-4">
            <a
              href="/"
              className="text-lg sm:text-xl lg:text-2xl font-bold text-white hover:text-hopkins-200 transition-colors duration-200"
            >
              {BRANDING.APP_NAME}
            </a>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <ChatInterface />
      </main>
    </div>
  );
}

export default App;
