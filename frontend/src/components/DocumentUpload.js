import React, { useState } from 'react';
import { useFileUpload } from '../hooks';
import { LoadingSpinner, ProgressBar, StatusAlert } from './common';
import { UPLOAD_CONFIG } from '../config/constants';

const UploadIcon = () => (
  <svg
    className="mx-auto h-12 w-12 text-gray-400 mb-4"
    stroke="currentColor"
    fill="none"
    viewBox="0 0 48 48"
  >
    <path
      d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

const UploadingState = ({
  currentFileName,
  uploadProgress,
  currentFileProgress,
}) => {
  const overallProgress =
    ((uploadProgress.current + currentFileProgress / 100) / uploadProgress.total) * 100;

  return (
    <div className="flex flex-col items-center px-4">
      <LoadingSpinner size="lg" className="mb-4" />

      <p className="text-gray-900 font-medium mb-2">{currentFileName}</p>

      <p className="text-gray-600 text-sm mb-2">
        File {uploadProgress.current + 1} of {uploadProgress.total}
      </p>

      <ProgressBar
        progress={currentFileProgress}
        variant="primary"
        height="md"
        label="Upload Progress"
        className="w-full max-w-md mb-2"
      />

      <ProgressBar
        progress={overallProgress}
        variant="success"
        height="sm"
        label="Overall Progress"
        className="w-full max-w-md mt-2"
      />

      <p className="text-xs text-gray-500 mt-3">
        Processing may take a while for the first upload (downloading embedding model)
      </p>
    </div>
  );
};

const IdleState = ({ onFileSelect }) => (
  <>
    <UploadIcon />
    <p className="text-gray-600 mb-2">
      <span className="font-medium">Click to upload</span> or drag and drop
    </p>
    <p className="text-sm text-gray-500">
      PDF, DOCX, TXT, HTML files up to {UPLOAD_CONFIG.MAX_FILE_SIZE_MB}MB each
    </p>
    <p className="text-sm text-raspberry-600 font-medium">Multiple files supported</p>
    <input
      type="file"
      className="hidden"
      onChange={onFileSelect}
      accept={UPLOAD_CONFIG.ALLOWED_EXTENSIONS.join(',')}
      id="file-upload"
      multiple
    />
    <label
      htmlFor="file-upload"
      className="mt-4 inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-raspberry-500 hover:bg-raspberry-600 cursor-pointer"
    >
      Select Files
    </label>
  </>
);

const SupportedFormats = () => (
  <div className="mt-6 text-sm text-gray-600">
    <h3 className="font-medium mb-2">Supported document types:</h3>
    <ul className="list-disc list-inside space-y-1">
      <li>PDF documents (.pdf)</li>
      <li>Word documents (.docx)</li>
      <li>Text files (.txt)</li>
      <li>HTML files (.html, .htm)</li>
    </ul>
  </div>
);

const DocumentUpload = ({ onDocumentUploaded }) => {
  const [dragActive, setDragActive] = useState(false);
  const {
    uploadStatus,
    isUploading,
    uploadProgress,
    currentFileProgress,
    currentFileName,
    uploadFiles,
  } = useFileUpload(onDocumentUploaded);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      uploadFiles(Array.from(e.dataTransfer.files));
    }
  };

  const handleFileInput = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      uploadFiles(Array.from(e.target.files));
    }
  };

  const dropzoneClasses = `
    border-2 border-dashed rounded-lg p-8 text-center transition-colors
    ${dragActive ? 'border-raspberry-400 bg-raspberry-50' : 'border-gray-300 hover:border-gray-400'}
  `;

  return (
    <div className="bg-white rounded-lg shadow-sm border p-6">
      <h2 className="text-lg font-semibold text-gray-900 mb-4">
        Upload City Documents
      </h2>

      <div
        className={dropzoneClasses}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        {isUploading ? (
          <UploadingState
            currentFileName={currentFileName}
            uploadProgress={uploadProgress}
            currentFileProgress={currentFileProgress}
          />
        ) : (
          <IdleState onFileSelect={handleFileInput} />
        )}
      </div>

      {uploadStatus.length > 0 && (
        <div className="mt-4 space-y-2">
          {uploadStatus.map((status, index) => (
            <StatusAlert
              key={index}
              type={status.type}
              title={status.fileName}
              message={status.message}
            />
          ))}
        </div>
      )}

      <SupportedFormats />
    </div>
  );
};

export default DocumentUpload;
