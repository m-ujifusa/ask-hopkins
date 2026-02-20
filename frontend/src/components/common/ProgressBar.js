import React from 'react';

const VARIANTS = {
  primary: 'bg-blue-600',
  success: 'bg-green-600',
  danger: 'bg-red-600',
};

const HEIGHTS = {
  sm: 'h-2',
  md: 'h-3',
  lg: 'h-4',
};

const ProgressBar = ({
  progress,
  variant = 'primary',
  height = 'md',
  label,
  showPercentage = true,
  className = '',
}) => {
  const colorClass = VARIANTS[variant] || VARIANTS.primary;
  const heightClass = HEIGHTS[height] || HEIGHTS.md;
  const clampedProgress = Math.min(100, Math.max(0, progress));

  return (
    <div className={className}>
      {(label || showPercentage) && (
        <div className="flex justify-between text-xs text-gray-600 mb-1">
          {label && <span>{label}</span>}
          {showPercentage && <span>{Math.round(clampedProgress)}%</span>}
        </div>
      )}
      <div className={`w-full bg-gray-200 rounded-full ${heightClass}`}>
        <div
          className={`${colorClass} ${heightClass} rounded-full transition-all duration-200`}
          style={{ width: `${clampedProgress}%` }}
        />
      </div>
    </div>
  );
};

export default ProgressBar;
