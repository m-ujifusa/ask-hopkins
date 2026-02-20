import React from 'react';

const PDFPanel = ({ isOpen, pdfUrl, pageNumber, previewText, onClose, filename }) => {
  if (!isOpen) return null;

  // Construct PDF URL with page anchor
  const fullUrl = pageNumber ? `${pdfUrl}#page=${pageNumber}` : pdfUrl;

  return (
    <div className="fixed inset-y-0 right-0 w-full sm:w-1/2 lg:w-2/5 bg-white shadow-2xl border-l border-neutral-200 z-50 flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-neutral-200 bg-neutral-50">
        <div className="flex-1 min-w-0">
          <h3 className="text-sm font-medium text-neutral-900 truncate">
            {filename}
          </h3>
          {pageNumber && (
            <p className="text-xs text-neutral-500">Page {pageNumber}</p>
          )}
        </div>
        <button
          onClick={onClose}
          className="ml-4 p-2 text-neutral-500 hover:text-neutral-700 hover:bg-neutral-100 rounded-lg transition-colors"
          aria-label="Close panel"
        >
          <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
            <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clipRule="evenodd" />
          </svg>
        </button>
      </div>

      {/* Preview text */}
      {previewText && (
        <div className="px-4 py-3 bg-hopkins-50 border-b border-neutral-200">
          <p className="text-xs text-neutral-500 mb-1 font-medium">Referenced text:</p>
          <p className="text-sm text-neutral-700 line-clamp-3">{previewText}</p>
        </div>
      )}

      {/* PDF Viewer */}
      <div className="flex-1 bg-neutral-100">
        <iframe
          src={fullUrl}
          className="w-full h-full border-0"
          title={`PDF: ${filename}`}
        />
      </div>
    </div>
  );
};

export default PDFPanel;
