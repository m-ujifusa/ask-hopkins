import React from 'react';

const VARIANTS = {
  success: {
    container: 'bg-green-50 text-green-800 border border-green-200',
    icon: 'text-green-400',
  },
  error: {
    container: 'bg-red-50 text-red-800 border border-red-200',
    icon: 'text-red-400',
  },
  warning: {
    container: 'bg-yellow-50 text-yellow-800 border border-yellow-200',
    icon: 'text-yellow-400',
  },
  info: {
    container: 'bg-blue-50 text-blue-800 border border-blue-200',
    icon: 'text-blue-400',
  },
};

const SuccessIcon = ({ className }) => (
  <svg className={className} fill="currentColor" viewBox="0 0 20 20">
    <path
      fillRule="evenodd"
      d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
      clipRule="evenodd"
    />
  </svg>
);

const ErrorIcon = ({ className }) => (
  <svg className={className} fill="currentColor" viewBox="0 0 20 20">
    <path
      fillRule="evenodd"
      d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
      clipRule="evenodd"
    />
  </svg>
);

const StatusAlert = ({ type = 'info', title, message }) => {
  const variant = VARIANTS[type] || VARIANTS.info;
  const Icon = type === 'success' ? SuccessIcon : ErrorIcon;

  return (
    <div className={`p-3 rounded-md ${variant.container}`}>
      <div className="flex items-start">
        <div className="flex-shrink-0">
          <Icon className={`h-5 w-5 ${variant.icon}`} />
        </div>
        <div className="ml-3 flex-1">
          {title && <p className="text-sm font-medium">{title}</p>}
          {message && <p className="text-sm">{message}</p>}
        </div>
      </div>
    </div>
  );
};

export default StatusAlert;
