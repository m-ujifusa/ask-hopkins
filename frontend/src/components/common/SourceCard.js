import React from 'react';

const SourceCard = ({ filename, preview, similarityScore }) => {
  return (
    <div className="text-xs bg-white p-2 rounded border">
      <p className="font-medium">{filename}</p>
      {preview && <p className="text-gray-600 mt-1">{preview}</p>}
      {similarityScore !== undefined && (
        <p className="text-gray-500 mt-1">
          Similarity: {(similarityScore * 100).toFixed(1)}%
        </p>
      )}
    </div>
  );
};

export default SourceCard;
