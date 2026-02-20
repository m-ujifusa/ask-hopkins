import React, { useState, useEffect } from 'react';

const PDFViewer = ({ pdfUrl, pageNumber, previewText, filename }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const [isMobile, setIsMobile] = useState(false);

  // Detect mobile devices
  useEffect(() => {
    const checkMobile = () => {
      const userAgent = navigator.userAgent || navigator.vendor || window.opera;
      const mobileRegex = /android|webos|iphone|ipad|ipod|blackberry|iemobile|opera mini/i;
      const isSmallScreen = window.innerWidth < 768;
      setIsMobile(mobileRegex.test(userAgent.toLowerCase()) || isSmallScreen);
    };

    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  // Construct PDF URL with page anchor (only if we have a valid page number)
  const fullUrl = pageNumber ? `${pdfUrl}#page=${pageNumber}` : pdfUrl;

  return (
    <div className="flex flex-col flex-1 min-h-0 bg-white">
      {/* Preview text - collapsed by default, click to expand */}
      {previewText && (
        <div
          className="flex-shrink-0 px-4 py-2 bg-hopkins-50 border-b border-neutral-200 cursor-pointer select-none"
          onClick={() => setIsExpanded(!isExpanded)}
        >
          <div className="max-w-4xl mx-auto">
            <p className="text-xs text-neutral-500 font-medium flex items-center gap-1">
              <svg
                xmlns="http://www.w3.org/2000/svg"
                className={`h-3 w-3 transition-transform duration-200 ${isExpanded ? 'rotate-90' : ''}`}
                viewBox="0 0 20 20"
                fill="currentColor"
              >
                <path fillRule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clipRule="evenodd" />
              </svg>
              Referenced text
              <span className="text-neutral-400 font-normal ml-1">
                ({isExpanded ? 'click to collapse' : 'click to expand'})
              </span>
            </p>
            {isExpanded && (
              <p className="text-sm text-neutral-700 mt-2">
                {previewText}
              </p>
            )}
          </div>
        </div>
      )}

      {/* PDF Viewer - different approaches for mobile vs desktop */}
      <div className="flex-1 min-h-0 relative">
        {isMobile ? (
          /* Mobile: Show button to open PDF in new tab */
          <div className="absolute inset-0 flex flex-col items-center justify-center bg-neutral-100 p-6 text-center">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              className="h-16 w-16 text-neutral-400 mb-4"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            <h3 className="text-lg font-medium text-neutral-700 mb-2">
              {filename}
            </h3>
            {pageNumber && (
              <p className="text-sm text-neutral-500 mb-4">
                Page {pageNumber}
              </p>
            )}
            <p className="text-sm text-neutral-500 mb-6 max-w-xs">
              For the best experience on mobile, open the PDF in your device's viewer.
            </p>
            <a
              href={fullUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 px-6 py-3 bg-hopkins-500 text-white rounded-lg font-medium hover:bg-hopkins-600 transition-colors"
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                className="h-5 w-5"
                viewBox="0 0 20 20"
                fill="currentColor"
              >
                <path d="M11 3a1 1 0 100 2h2.586l-6.293 6.293a1 1 0 101.414 1.414L15 6.414V9a1 1 0 102 0V4a1 1 0 00-1-1h-5z" />
                <path d="M5 5a2 2 0 00-2 2v8a2 2 0 002 2h8a2 2 0 002-2v-3a1 1 0 10-2 0v3H5V7h3a1 1 0 000-2H5z" />
              </svg>
              Open PDF
            </a>
          </div>
        ) : (
          /* Desktop: Embedded iframe */
          <iframe
            src={fullUrl}
            className="absolute inset-0 w-full h-full border-0"
            title={`PDF: ${filename}`}
          />
        )}
      </div>
    </div>
  );
};

export default PDFViewer;
