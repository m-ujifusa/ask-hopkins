import React from 'react';

const TabButton = ({ isActive, onClick, children }) => {
  const baseClasses = 'px-4 py-2 transition-colors';
  const activeClasses = 'bg-white/20 text-white border-b-2 border-white';
  const inactiveClasses = 'text-white/70 hover:bg-white/10 hover:text-white';

  return (
    <button
      onClick={onClick}
      className={`${baseClasses} ${isActive ? activeClasses : inactiveClasses}`}
    >
      {children}
    </button>
  );
};

export default TabButton;
