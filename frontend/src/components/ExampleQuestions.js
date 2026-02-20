import React from 'react';
import { EXAMPLE_QUESTIONS } from '../config/constants';

const ExampleQuestions = ({ onQuestionClick }) => {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
      {EXAMPLE_QUESTIONS.map((category) => (
        <div
          key={category.category}
          className="bg-white border-2 border-raspberry-200 rounded-xl p-5 hover:border-raspberry-400 hover:shadow-md transition-all"
        >
          <div className="flex items-center gap-2 mb-2">
            <span className="text-2xl" role="img" aria-label={category.category}>
              {category.icon}
            </span>
            <h4 className="font-semibold text-raspberry-700">
              {category.category}
            </h4>
          </div>
          {category.description && (
            <p className="text-xs text-neutral-500 mb-3 ml-9">
              {category.description}
            </p>
          )}
          <div className="space-y-1">
            {category.questions.map((question, index) => (
              <button
                key={index}
                onClick={() => onQuestionClick(question)}
                className="w-full text-left text-sm text-neutral-700 hover:text-raspberry-700 hover:bg-raspberry-50 px-3 py-2 rounded-lg transition-colors"
              >
                {question}
              </button>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
};

export default ExampleQuestions;
