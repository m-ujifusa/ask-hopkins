import React, { useMemo, useState } from 'react';
import { MESSAGE_TYPES, API_CONFIG } from '../../config/constants';

const MESSAGE_STYLES = {
  [MESSAGE_TYPES.USER]: 'bg-neutral-50 text-neutral-900 border-l-4 border-raspberry-500',
  [MESSAGE_TYPES.ASSISTANT]: 'bg-transparent text-neutral-900',
  [MESSAGE_TYPES.ERROR]: 'bg-red-50 text-red-900 border-l-4 border-red-500',
};

// Extract page number from section string (only if it's "Page X" format)
const extractPageNumber = (section) => {
  if (!section) return null;
  // Only match "Page X" format, not section numbers like "Section 20-150"
  const match = section.match(/^Page\s+(\d+)$/i);
  return match ? parseInt(match[1], 10) : null;
};

// Parse content to extract PDF citations and convert to numbered references
// Supports formats: (filename.pdf) or (filename.pdf|Section X-XX)
const parseContentWithReferences = (content) => {
  // Pattern matches: (filename.pdf) or (filename.pdf|Section info)
  const citationPattern = /\(([a-zA-Z0-9\-_]+\.pdf)(?:\|([^)]+))?\)/g;
  const citations = new Map(); // Map to track unique citations and their reference numbers
  let referenceCounter = 0;
  let match;

  // First pass: find all citations and assign reference numbers
  // Key is "filename|section" to track unique filename+section combinations
  while ((match = citationPattern.exec(content)) !== null) {
    const filename = match[1];
    const section = match[2] || null;
    const citationKey = section ? `${filename}|${section}` : filename;

    // Assign a reference number if this is a new citation
    if (!citations.has(citationKey)) {
      referenceCounter++;
      citations.set(citationKey, {
        refNumber: referenceCounter,
        filename,
        section,
      });
    }
  }

  // Convert Map to array for references section
  const references = Array.from(citations.values()).sort((a, b) => a.refNumber - b.refNumber);

  return { references };
};

// Clickable citation badge with tooltip
const CitationBadge = ({ refNumber, filename, section, preview, onCitationClick }) => {
  const [showTooltip, setShowTooltip] = useState(false);

  // Extract page number from section (only "Page X" format, not section numbers)
  const pageNumber = extractPageNumber(section);

  const handleClick = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (onCitationClick) {
      onCitationClick({
        filename,
        section,
        pageNumber,
        preview,
        pdfUrl: `${API_CONFIG.INGESTION_URL}/pdfs/${filename}`,
      });
    }
  };

  return (
    <span className="relative inline-block">
      <sup
        className="text-hopkins-600 font-medium cursor-pointer hover:text-hopkins-800 hover:bg-hopkins-100 px-0.5 rounded transition-colors"
        onClick={handleClick}
        onMouseEnter={() => setShowTooltip(true)}
        onMouseLeave={() => setShowTooltip(false)}
      >
        [{refNumber}]
      </sup>
      {showTooltip && preview && (
        <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 w-64 p-2 bg-neutral-800 text-white text-xs rounded-lg shadow-lg z-50 pointer-events-none">
          <p className="text-neutral-300 mb-1 font-medium">{filename} {section && `(${section})`}</p>
          <p className="line-clamp-3">{preview}</p>
          <div className="absolute top-full left-1/2 -translate-x-1/2 border-4 border-transparent border-t-neutral-800" />
        </div>
      )}
    </span>
  );
};

// Render a single line with citations converted to clickable superscripts
const renderLineWithCitations = (line, lineIndex, citationMap, referenceData, onCitationClick) => {
  const citationPattern = /\(([a-zA-Z0-9\-_]+\.pdf)(?:\|([^)]+))?\)/g;
  const parts = [];
  let lastIndex = 0;
  let match;

  while ((match = citationPattern.exec(line)) !== null) {
    // Add text before the match
    if (match.index > lastIndex) {
      parts.push({
        type: 'text',
        content: line.substring(lastIndex, match.index),
      });
    }

    const filename = match[1];
    const section = match[2] || null;
    const citationKey = section ? `${filename}|${section}` : filename;
    const refNumber = citationMap.get(citationKey) || 1;

    // Find the reference data for this citation
    const refData = referenceData.find(r => r.refNumber === refNumber);

    parts.push({
      type: 'citation',
      refNumber,
      filename,
      section,
      preview: refData?.preview || null,
    });

    lastIndex = citationPattern.lastIndex;
  }

  // Add remaining text
  if (lastIndex < line.length) {
    parts.push({
      type: 'text',
      content: line.substring(lastIndex),
    });
  }

  return (
    <React.Fragment key={lineIndex}>
      {parts.map((part, partIndex) => {
        if (part.type === 'text') {
          return <span key={`${lineIndex}-${partIndex}`}>{part.content}</span>;
        } else if (part.type === 'citation') {
          return (
            <CitationBadge
              key={`${lineIndex}-${partIndex}`}
              refNumber={part.refNumber}
              filename={part.filename}
              section={part.section}
              preview={part.preview}
              onCitationClick={onCitationClick}
            />
          );
        }
        return null;
      })}
    </React.Fragment>
  );
};

// Component to render message content with numbered citations
const MessageContent = ({ content, isUser, sources, onCitationClick }) => {
  const { references, citationMap, referenceData } = useMemo(() => {
    const result = parseContentWithReferences(content);

    // Build a map from citation key to reference number for consistent numbering
    const map = new Map();
    result.references.forEach(ref => {
      const key = ref.section ? `${ref.filename}|${ref.section}` : ref.filename;
      map.set(key, ref.refNumber);
    });

    // Match citations to sources for preview text
    // Sources have preview text that starts with [PAGE:X]
    const refData = result.references.map(ref => {
      // Try to find matching source by filename and page
      let matchedSource = null;
      if (sources && ref.section) {
        // Extract page number from section (e.g., "Page 39" -> "39")
        const pageMatch = ref.section.match(/(\d+)/);
        const targetPage = pageMatch ? pageMatch[1] : null;

        if (targetPage) {
          matchedSource = sources.find(s => {
            if (s.filename !== ref.filename) return false;
            // Check if source preview contains the page marker
            return s.preview && s.preview.includes(`[PAGE:${targetPage}]`);
          });
        }
      }

      // Fallback: match by filename only
      if (!matchedSource && sources) {
        matchedSource = sources.find(s => s.filename === ref.filename);
      }

      return {
        ...ref,
        preview: matchedSource?.preview?.replace(/\[PAGE:\d+\]\s*/g, '').substring(0, 200) || null,
      };
    });

    return { references: result.references, citationMap: map, referenceData: refData };
  }, [content, sources]);

  if (isUser) {
    return <p className="whitespace-pre-wrap">{content}</p>;
  }

  // Split into lines for rendering
  const lines = content.split('\n');

  return (
    <div>
      <div className="whitespace-pre-wrap">
        {lines.map((line, index) => (
          <React.Fragment key={index}>
            {renderLineWithCitations(line, index, citationMap, referenceData, onCitationClick)}
            {index < lines.length - 1 && '\n'}
          </React.Fragment>
        ))}
      </div>

      {/* References section */}
      {referenceData.length > 0 && (
        <div className="mt-4 pt-3 border-t border-neutral-200">
          <div className="text-xs space-y-1">
            {referenceData.map(({ refNumber, filename, section, preview }) => {
              const pageNumber = extractPageNumber(section);

              return (
                <div key={refNumber} className="flex items-start group">
                  <span className="text-neutral-600 mr-2 flex-shrink-0">[{refNumber}]</span>
                  <div className="break-all">
                    <button
                      onClick={() => onCitationClick && onCitationClick({
                        filename,
                        section,
                        pageNumber,
                        preview,
                        pdfUrl: `${API_CONFIG.INGESTION_URL}/pdfs/${filename}`,
                      })}
                      className="text-hopkins-600 hover:text-hopkins-700 hover:underline text-left"
                    >
                      {filename}
                    </button>
                    {section && (
                      <span className="text-neutral-500 ml-1">
                        ({section})
                      </span>
                    )}
                    <span className="text-neutral-400 ml-2 opacity-0 group-hover:opacity-100 transition-opacity">
                      Click to view
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};

const MessageBubble = ({ message, onCitationClick }) => {
  const { type, content, timestamp, sources } = message;
  const isUser = type === MESSAGE_TYPES.USER;
  const styleClass = MESSAGE_STYLES[type] || MESSAGE_STYLES[MESSAGE_TYPES.ASSISTANT];

  return (
    <div className="w-full py-4 sm:py-6">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className={`${styleClass} px-6 py-4 rounded-lg`}>
          <div>
            <div className="leading-relaxed">
              <MessageContent
                content={content}
                isUser={isUser}
                sources={sources}
                onCitationClick={onCitationClick}
              />
            </div>
            <p className="text-xs opacity-70 mt-2">
              {timestamp.toLocaleTimeString()}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default MessageBubble;
