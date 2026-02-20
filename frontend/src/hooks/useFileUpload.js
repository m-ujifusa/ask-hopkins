import { useState, useCallback } from 'react';
import { ingestionService } from '../services/api';
import { UPLOAD_CONFIG } from '../config/constants';

const useFileUpload = (onUploadComplete) => {
  const [uploadStatus, setUploadStatus] = useState([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState({ current: 0, total: 0 });
  const [currentFileProgress, setCurrentFileProgress] = useState(0);
  const [currentFileName, setCurrentFileName] = useState('');

  const validateFile = useCallback((file) => {
    const fileExtension = '.' + file.name.split('.').pop().toLowerCase();

    if (!UPLOAD_CONFIG.ALLOWED_EXTENSIONS.includes(fileExtension)) {
      return {
        valid: false,
        error: `Unsupported file type. Please upload: ${UPLOAD_CONFIG.ALLOWED_EXTENSIONS.join(', ')}`,
      };
    }

    if (file.size > UPLOAD_CONFIG.MAX_FILE_SIZE_BYTES) {
      return {
        valid: false,
        error: `File size must be less than ${UPLOAD_CONFIG.MAX_FILE_SIZE_MB}MB`,
      };
    }

    return { valid: true };
  }, []);

  const uploadFiles = useCallback(async (files) => {
    const validFiles = [];
    const statusUpdates = [];

    // Validate all files first
    for (const file of files) {
      const validation = validateFile(file);
      if (!validation.valid) {
        statusUpdates.push({
          fileName: file.name,
          type: 'error',
          message: validation.error,
        });
      } else {
        validFiles.push(file);
      }
    }

    if (validFiles.length === 0) {
      setUploadStatus(statusUpdates);
      return;
    }

    setIsUploading(true);
    setUploadStatus([]);
    setUploadProgress({ current: 0, total: validFiles.length });

    // Upload files sequentially
    for (let i = 0; i < validFiles.length; i++) {
      const file = validFiles[i];
      setUploadProgress({ current: i, total: validFiles.length });
      setCurrentFileName(file.name);
      setCurrentFileProgress(0);

      try {
        const response = await ingestionService.uploadFile(file, (progressEvent) => {
          const percentCompleted = Math.round(
            (progressEvent.loaded * 100) / progressEvent.total
          );
          setCurrentFileProgress(percentCompleted);
        });

        statusUpdates.push({
          fileName: file.name,
          type: 'success',
          message: `Successfully uploaded. Created ${response.chunks_created} chunks.`,
        });
      } catch (error) {
        statusUpdates.push({
          fileName: file.name,
          type: 'error',
          message: `Upload failed: ${error.response?.data?.detail || error.message}`,
        });
      }
    }

    setUploadStatus(statusUpdates);
    setIsUploading(false);
    setUploadProgress({ current: 0, total: 0 });

    if (onUploadComplete) {
      onUploadComplete();
    }
  }, [validateFile, onUploadComplete]);

  const clearStatus = useCallback(() => {
    setUploadStatus([]);
  }, []);

  return {
    uploadStatus,
    isUploading,
    uploadProgress,
    currentFileProgress,
    currentFileName,
    uploadFiles,
    clearStatus,
  };
};

export default useFileUpload;
