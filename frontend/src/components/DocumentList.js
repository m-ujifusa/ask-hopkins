import React, { useState } from 'react';
import { EmptyState } from './common';

const DocumentIcon = () => (
  <svg
    className="h-12 w-12 text-gray-400"
    fill="none"
    viewBox="0 0 24 24"
    stroke="currentColor"
  >
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
    />
  </svg>
);

const TrashIcon = () => (
  <svg
    className="h-4 w-4"
    fill="none"
    viewBox="0 0 24 24"
    stroke="currentColor"
  >
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
    />
  </svg>
);

const DocumentCard = ({ document, onDelete }) => {
  const { document_id, filename, chunks } = document;
  const [isDeleting, setIsDeleting] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);

  const handleDeleteClick = () => {
    setShowConfirm(true);
  };

  const handleConfirmDelete = async () => {
    setIsDeleting(true);
    try {
      await onDelete(document_id, filename);
      setShowConfirm(false);
    } catch (error) {
      console.error('Delete failed:', error);
      setIsDeleting(false);
      setShowConfirm(false);
    }
  };

  const handleCancelDelete = () => {
    setShowConfirm(false);
  };

  return (
    <div className="border border-gray-200 rounded-lg p-4 hover:border-gray-300 transition-colors relative">
      <div className="flex items-start justify-between">
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-gray-900 truncate" title={filename}>
            {filename}
          </p>
          <p className="text-xs text-gray-500 mt-1">
            {chunks} chunk{chunks !== 1 ? 's' : ''}
          </p>
        </div>
        <div className="flex-shrink-0 ml-2 flex items-center gap-2">
          <div className="w-2 h-2 bg-green-400 rounded-full" title="Available" />
          <button
            onClick={handleDeleteClick}
            disabled={isDeleting}
            className="text-gray-400 hover:text-red-600 transition-colors disabled:opacity-50"
            title="Delete document"
          >
            <TrashIcon />
          </button>
        </div>
      </div>

      <div className="mt-3">
        <p className="text-xs text-gray-400">ID: {document_id.substring(0, 8)}...</p>
      </div>

      {showConfirm && (
        <div className="absolute inset-0 bg-white bg-opacity-95 rounded-lg flex flex-col items-center justify-center p-4">
          <p className="text-sm font-medium text-gray-900 mb-3 text-center">
            Delete this document?
          </p>
          <p className="text-xs text-gray-600 mb-4 text-center">
            This will remove {chunks} chunk{chunks !== 1 ? 's' : ''}
          </p>
          <div className="flex gap-2">
            <button
              onClick={handleCancelDelete}
              disabled={isDeleting}
              className="px-3 py-1 text-sm font-medium text-gray-700 bg-gray-100 hover:bg-gray-200 rounded disabled:opacity-50"
            >
              Cancel
            </button>
            <button
              onClick={handleConfirmDelete}
              disabled={isDeleting}
              className="px-3 py-1 text-sm font-medium text-white bg-red-600 hover:bg-red-700 rounded disabled:opacity-50"
            >
              {isDeleting ? 'Deleting...' : 'Delete'}
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

const DocumentGrid = ({ documents, onDelete }) => (
  <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
    {documents.map((doc) => (
      <DocumentCard key={doc.document_id} document={doc} onDelete={onDelete} />
    ))}
  </div>
);

const DocumentList = ({ documents, onRefresh, onDelete }) => {
  const documentCount = documents.length;
  const pluralSuffix = documentCount !== 1 ? 's' : '';

  return (
    <div className="bg-white rounded-lg shadow-sm border">
      <div className="p-6 border-b">
        <div className="flex justify-between items-center">
          <h2 className="text-lg font-semibold text-gray-900">
            Uploaded Documents
          </h2>
          <button
            onClick={onRefresh}
            className="px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 hover:bg-gray-200 rounded-md transition-colors"
          >
            Refresh
          </button>
        </div>
        <p className="text-sm text-gray-600 mt-1">
          {documentCount} document{pluralSuffix} available for querying
        </p>
      </div>

      <div className="p-6">
        {documentCount === 0 ? (
          <EmptyState
            icon={<DocumentIcon />}
            title="No documents uploaded yet"
            subtitle='Use the "Upload Documents" tab to add city documents'
          />
        ) : (
          <DocumentGrid documents={documents} onDelete={onDelete} />
        )}
      </div>
    </div>
  );
};

export default DocumentList;
