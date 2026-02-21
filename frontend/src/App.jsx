import { useState } from 'react';
import Header from './components/Header';
import InputSection from './components/InputSection';
import ResultsSection from './components/ResultsSection';
import Footer from './components/Footer';
import { processDocument, uploadDocument } from './services/api';

function App() {
  const [step, setStep] = useState('input'); // 'input' | 'processing' | 'results'
  const [results, setResults] = useState(null);
  const [error, setError] = useState(null);
  const [processingStatus, setProcessingStatus] = useState('');

  const handleProcess = async ({ file, text }) => {
    setError(null);
    setStep('processing');
    setProcessingStatus('Uploading document...');

    try {
      let documentText = text;

      // If file is provided, extract text first
      if (file) {
        setProcessingStatus('Extracting text from document...');
        const uploadResult = await uploadDocument(file);
        documentText = uploadResult.extracted_text;
        setProcessingStatus(`Text extracted using ${uploadResult.extraction_method}. Analyzing clauses...`);
      } else {
        setProcessingStatus('Segmenting clauses...');
      }

      setProcessingStatus('Analyzing document with AI...');
      const analysisResults = await processDocument(documentText, 'en');

      setResults(analysisResults);
      setStep('results');
    } catch (err) {
      console.error('Processing error:', err);
      setError(err.response?.data?.detail || err.message || 'Failed to process document');
      setStep('input');
    }
  };

  const handleReset = () => {
    setStep('input');
    setResults(null);
    setError(null);
    setProcessingStatus('');
  };

  return (
    <div className="min-h-screen flex flex-col bg-gradient-to-br from-slate-50 via-blue-50/30 to-indigo-50/20">
      <Header />
      
      <main className="flex-1 container mx-auto px-4 py-8 max-w-7xl">
        {step === 'input' && (
          <InputSection
            onProcess={handleProcess}
            error={error}
          />
        )}
        
        {step === 'processing' && (
          <ProcessingView status={processingStatus} />
        )}
        
        {step === 'results' && results && (
          <ResultsSection
            results={results}
            onReset={handleReset}
          />
        )}
      </main>
      
      <Footer />
    </div>
  );
}

function ProcessingView({ status }) {
  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] gap-8">
      <div className="relative">
        {/* Outer ring */}
        <div className="w-24 h-24 rounded-full border-4 border-primary-100 absolute inset-0"></div>
        {/* Spinning ring */}
        <div className="w-24 h-24 rounded-full border-4 border-transparent border-t-primary-600 border-r-primary-400 animate-spin"></div>
        {/* Inner icon */}
        <div className="absolute inset-0 flex items-center justify-center">
          <svg className="w-10 h-10 text-primary-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
              d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
        </div>
      </div>

      <div className="text-center space-y-2">
        <h2 className="text-2xl font-bold text-gray-800">Analyzing Your Document</h2>
        <p className="text-gray-500 text-lg animate-pulse">{status}</p>
      </div>

      <div className="flex flex-col items-center gap-3 text-sm text-gray-400 max-w-md text-center">
        <div className="flex items-center gap-6">
          <Step label="OCR Extraction" />
          <div className="h-px w-8 bg-gray-200"></div>
          <Step label="Clause Segmentation" />
          <div className="h-px w-8 bg-gray-200"></div>
          <Step label="AI Analysis" />
          <div className="h-px w-8 bg-gray-200"></div>
          <Step label="Risk Detection" />
        </div>
        <p className="text-xs mt-2">This may take 30–90 seconds depending on document size</p>
      </div>
    </div>
  );
}

function Step({ label }) {
  return (
    <div className="flex flex-col items-center gap-1">
      <div className="w-2 h-2 rounded-full bg-primary-400 animate-pulse"></div>
      <span className="text-xs whitespace-nowrap">{label}</span>
    </div>
  );
}

export default App;
