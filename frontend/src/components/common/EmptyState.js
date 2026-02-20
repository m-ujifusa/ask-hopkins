import React from 'react';

const EmptyState = ({ icon, title, subtitle }) => {
  return (
    <div className="text-center py-8">
      {icon && (
        <div className="mx-auto mb-4">
          {icon}
        </div>
      )}
      {title && (
        <p className="text-gray-500 text-lg mb-2">{title}</p>
      )}
      {subtitle && (
        <p className="text-gray-400 text-sm">{subtitle}</p>
      )}
    </div>
  );
};

export default EmptyState;
