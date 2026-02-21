import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, FileText, X, AlertCircle, Zap, Search, Scissors, Globe, ShieldAlert } from 'lucide-react';

const ACCEPTED_TYPES = {
  'application/pdf': ['.pdf'],
  'image/png': ['.png'],
  'image/jpeg': ['.jpg', '.jpeg'],
  'image/tiff': ['.tiff', '.tif'],
};

export default function InputSection({ onProcess, error }) {
  const [activeTab, setActiveTab] = useState('upload'); // 'upload' | 'text'
  const [uploadedFile, setUploadedFile] = useState(null);
  const [textInput, setTextInput] = useState('');
  const [validationError, setValidationError] = useState('');

  const onDrop = useCallback((acceptedFiles, rejectedFiles) => {
    if (rejectedFiles.length > 0) {
      setValidationError(`Invalid file. Please upload PDF, PNG, JPG, JPEG, or TIFF files only.`);
      return;
    }
    if (acceptedFiles.length > 0) {
      const file = acceptedFiles[0];
      if (file.size > 10 * 1024 * 1024) {
        setValidationError('File size exceeds 10 MB limit.');
        return;
      }
      setUploadedFile(file);
      setValidationError('');
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPTED_TYPES,
    maxFiles: 1,
    multiple: false,
  });

  const handleSubmit = (e) => {
    e.preventDefault();
    setValidationError('');

    if (activeTab === 'upload' && !uploadedFile) {
      setValidationError('Please upload a document to proceed.');
      return;
    }

    if (activeTab === 'text' && textInput.trim().length < 50) {
      setValidationError('Please enter at least 50 characters of legal text.');
      return;
    }

    onProcess({
      file: activeTab === 'upload' ? uploadedFile : null,
      text: activeTab === 'text' ? textInput : null,
    });
  };

  const removeFile = (e) => {
    e.stopPropagation();
    setUploadedFile(null);
    setValidationError('');
  };

  const displayError = error || validationError;

  return (
    <div className="max-w-3xl mx-auto space-y-8">
      {/* Hero section */}
      <div className="text-center space-y-4 pt-4">
        <div className="inline-flex items-center gap-2 px-4 py-2 bg-primary-50 text-primary-700 rounded-full text-sm font-medium border border-primary-100">
          <Zap className="w-4 h-4" />
          <span>AI-Powered Legal Analysis</span>
        </div>
        <h2 className="text-3xl sm:text-4xl font-bold text-gray-900 text-balance leading-tight">
          Understand Any Legal Document <br className="hidden sm:block" />
          <span className="text-primary-600">in Plain Language</span>
        </h2>
        <p className="text-gray-600 text-lg max-w-xl mx-auto text-balance">
          Upload contracts, agreements, or terms of service. 
          Get clause-by-clause simplifications with risk analysis instantly.
        </p>
      </div>

      {/* Main card */}
      <div className="card shadow-lg border-gray-200">
        {/* Tab Switcher */}
        <div className="flex bg-gray-100 rounded-lg p-1 mb-6">
          <button
            className={`flex-1 flex items-center justify-center gap-2 py-2.5 px-4 rounded-md text-sm font-medium transition-all ${
              activeTab === 'upload' ? 'tab-active shadow-sm' : 'tab-inactive'
            }`}
            onClick={() => setActiveTab('upload')}
          >
            <Upload className="w-4 h-4" />
            Upload Document
          </button>
          <button
            className={`flex-1 flex items-center justify-center gap-2 py-2.5 px-4 rounded-md text-sm font-medium transition-all ${
              activeTab === 'text' ? 'tab-active shadow-sm' : 'tab-inactive'
            }`}
            onClick={() => setActiveTab('text')}
          >
            <FileText className="w-4 h-4" />
            Paste Text
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          {/* Upload Area */}
          {activeTab === 'upload' && (
            <div>
              {!uploadedFile ? (
                <div
                  {...getRootProps()}
                  className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all duration-200 ${
                    isDragActive
                      ? 'border-primary-500 bg-primary-50 scale-[1.01]'
                      : 'border-gray-200 hover:border-primary-400 hover:bg-gray-50'
                  }`}
                >
                  <input {...getInputProps()} />
                  <div className="flex flex-col items-center gap-4">
                    <div className={`w-16 h-16 rounded-xl flex items-center justify-center transition-colors ${
                      isDragActive ? 'bg-primary-100' : 'bg-gray-100'
                    }`}>
                      <Upload className={`w-8 h-8 ${isDragActive ? 'text-primary-600' : 'text-gray-400'}`} />
                    </div>
                    <div>
                      <p className="font-semibold text-gray-700">
                        {isDragActive ? 'Drop your document here' : 'Drag & drop or click to upload'}
                      </p>
                      <p className="text-sm text-gray-400 mt-1">
                        PDF, PNG, JPG, JPEG, TIFF • Max 10 MB
                      </p>
                    </div>
                    <div className="flex items-center gap-3 text-xs text-gray-400">
                      <span className="flex items-center gap-1 px-2.5 py-1 bg-gray-100 rounded-full">
                        Digital PDF
                      </span>
                      <span className="flex items-center gap-1 px-2.5 py-1 bg-gray-100 rounded-full">
                        Scanned Document
                      </span>
                      <span className="flex items-center gap-1 px-2.5 py-1 bg-gray-100 rounded-full">
                        Photo of Contract
                      </span>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="flex items-center gap-4 p-4 bg-primary-50 border border-primary-200 rounded-xl">
                  <div className="flex-shrink-0 w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center">
                    <FileText className="w-6 h-6 text-primary-600" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="font-semibold text-gray-800 truncate">{uploadedFile.name}</p>
                    <p className="text-sm text-gray-500">
                      {(uploadedFile.size / 1024).toFixed(1)} KB • {uploadedFile.type || 'document'}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={removeFile}
                    className="flex-shrink-0 w-8 h-8 rounded-full bg-gray-200 hover:bg-red-100 hover:text-red-600 transition-colors flex items-center justify-center"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
              )}
            </div>
          )}

          {/* Text Input Area */}
          {activeTab === 'text' && (
            <div className="space-y-2">
              <label className="block text-sm font-medium text-gray-700">
                Paste Legal Text
              </label>
              <textarea
                value={textInput}
                onChange={(e) => setTextInput(e.target.value)}
                placeholder="Paste your legal document text here...&#10;&#10;Example: 'This Agreement is entered into as of the date first written above...'"
                rows={10}
                className="w-full border border-gray-200 rounded-xl p-4 text-sm text-gray-800 resize-none focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent placeholder-gray-400 transition-all scrollbar-thin"
              />
              <div className="flex justify-between text-xs text-gray-400">
                <span>Minimum 50 characters</span>
                <span className={textInput.length < 50 ? 'text-gray-400' : 'text-green-600 font-medium'}>
                  {textInput.length} characters
                </span>
              </div>
            </div>
          )}

          {/* Error */}
          {displayError && (
            <div className="flex items-start gap-3 p-4 bg-red-50 border border-red-200 rounded-xl text-sm text-red-700">
              <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
              <span>{displayError}</span>
            </div>
          )}

          {/* Submit Button */}
          <button type="submit" className="btn-primary w-full text-base py-3">
            <span className="flex items-center justify-center gap-2">
              <Search className="w-4 h-4" />
              Analyze Document
            </span>
          </button>
        </form>
      </div>

      {/* Feature highlights */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 stagger-children">
        {[
          { icon: <Search className="w-5 h-5" />, title: 'Hybrid OCR', desc: 'Digital + Scanned PDFs' },
          { icon: <Scissors className="w-5 h-5" />, title: 'Clause Detection', desc: 'Smart segmentation' },
          { icon: <ShieldAlert className="w-5 h-5" />, title: 'Risk Highlights', desc: 'Flagged for review' },
          { icon: <Globe className="w-5 h-5" />, title: 'Vernacular', desc: '5 Indian languages' },
        ].map((item) => (
          <div key={item.title} className="text-center p-4 bg-white rounded-xl border border-gray-100 shadow-sm">
            <div className="flex justify-center text-primary-500 mb-2">{item.icon}</div>
            <p className="text-sm font-semibold text-gray-800">{item.title}</p>
            <p className="text-xs text-gray-500 mt-0.5">{item.desc}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
