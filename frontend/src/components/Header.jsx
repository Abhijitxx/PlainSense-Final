import { FileText, Scale, Shield, Zap } from 'lucide-react';

export default function Header() {
  return (
    <header className="bg-white/80 backdrop-blur-md border-b border-gray-100 sticky top-0 z-50 shadow-sm">
      <div className="container mx-auto px-4 max-w-7xl">
        <div className="flex items-center justify-between h-16">
          {/* Logo & Brand */}
          <div className="flex items-center gap-3">
            <div className="flex items-center justify-center w-9 h-9 bg-primary-600 rounded-lg shadow-sm">
              <Scale className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-gray-900 leading-tight">PlainSense</h1>
              <p className="text-xs text-gray-500 leading-tight hidden sm:block">Legal Document Simplifier</p>
            </div>
          </div>

          {/* Feature badges */}
          <div className="hidden md:flex items-center gap-2">
            <FeatureBadge icon={<Shield className="w-3 h-3" />} label="Risk Detection" color="red" />
            <FeatureBadge icon={<Zap className="w-3 h-3" />} label="AI-Powered" color="yellow" />
            <FeatureBadge icon={<FileText className="w-3 h-3" />} label="PDF + OCR" color="blue" />
          </div>

          {/* Status indicator */}
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></div>
            <span className="hidden sm:inline text-xs font-medium text-gray-500">System Online</span>
          </div>
        </div>
      </div>
    </header>
  );
}

function FeatureBadge({ icon, label, color }) {
  const colorMap = {
    red: 'bg-red-50 text-red-600 border-red-100',
    yellow: 'bg-yellow-50 text-yellow-600 border-yellow-100',
    blue: 'bg-blue-50 text-blue-600 border-blue-100',
  };

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${colorMap[color]}`}>
      {icon}
      {label}
    </span>
  );
}
