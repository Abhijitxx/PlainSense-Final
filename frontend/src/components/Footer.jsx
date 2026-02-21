import { Scale, Cpu, FileText, FlaskConical } from 'lucide-react';

export default function Footer() {
  return (
    <footer className="bg-white border-t border-gray-100 py-6 mt-12">
      <div className="container mx-auto px-4 max-w-7xl">
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 text-sm text-gray-500">
          <div className="flex items-center gap-2">
            <Scale className="w-4 h-4 text-gray-400" />
            <p>
              <span className="font-semibold text-gray-700">PlainSense</span> — Hybrid Legal Document Simplification System
            </p>
          </div>
          <div className="flex items-center gap-4">
            <span className="flex items-center gap-1.5">
              <Cpu className="w-3.5 h-3.5" /> Powered by Google Gemini
            </span>
            <span className="hidden sm:inline">•</span>
            <span className="flex items-center gap-1.5">
              <FileText className="w-3.5 h-3.5" /> OCR via Tesseract + pdfplumber
            </span>
            <span className="hidden sm:inline">•</span>
            <span className="flex items-center gap-1.5">
              <FlaskConical className="w-3.5 h-3.5" /> Regex-based NER
            </span>
          </div>
        </div>
        <p className="text-xs text-center text-gray-400 mt-3">
          This tool provides AI-generated simplifications for informational purposes only.
          Always consult a qualified legal professional before signing any contract.
        </p>
      </div>
    </footer>
  );
}
