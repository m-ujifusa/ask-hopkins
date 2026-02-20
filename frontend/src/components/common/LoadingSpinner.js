import React from 'react';

const SIZES = {
  sm: 'h-4 w-4',
  md: 'h-6 w-6',
  lg: 'h-8 w-8',
};

const LoadingSpinner = ({ size = 'md', className = '' }) => {
  const sizeClass = SIZES[size] || SIZES.md;

  return (
    <div
      className={`animate-spin rounded-full border-b-2 border-blue-500 ${sizeClass} ${className}`}
      role="status"
      aria-label="Loading"
    />
  );
};

export default LoadingSpinner;
