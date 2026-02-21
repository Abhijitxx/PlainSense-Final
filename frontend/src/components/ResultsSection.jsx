import { useState } from 'react';
import { Download, RefreshCw, ChevronDown, ChevronUp, Shield, CheckCircle, XCircle, AlertTriangle, FileText, BarChart2, Globe, Loader2 } from 'lucide-react';
import ClauseCard from './ClauseCard';
import RiskSummary from './RiskSummary';
import MetricsPanel from './MetricsPanel';
import { downloadJSON, formatDate } from '../utils/helpers';
import { translateClauses } from '../services/api';

const TRANSLATION_LANGUAGES = [
  { code: 'hi', name: 'Hindi', native: 'हिन्दी' },
  { code: 'ta', name: 'Tamil', native: 'தமிழ்' },
  { code: 'mr', name: 'Marathi', native: 'मराठी' },
  { code: 'te', name: 'Telugu', native: 'తెలుగు' },
  { code: 'kn', name: 'Kannada', native: 'ಕನ್ನಡ' },
];

export default function ResultsSection({ results, onReset }) {
  const [activeView, setActiveView] = useState('clauses'); // 'clauses' | 'risks' | 'metrics'
  const [expandAll, setExpandAll] = useState(false);
  const [selectedLanguage, setSelectedLanguage] = useState('');
  const [translations, setTranslations] = useState([]);
  const [isTranslating, setIsTranslating] = useState(false);
  const [translationError, setTranslationError] = useState('');

  const { clauses = [], document_risk_summary = [], document_metrics = null } = results;

  // Statistics
  const totalClauses = clauses.length;
  const preservedCount = clauses.filter((c) => c.entities_preserved).length;
  const riskyCount = clauses.filter((c) => c.risks && c.risks.length > 0).length;
  const totalRisks = clauses.reduce((sum, c) => sum + (c.risks?.length || 0), 0);

  const handleLanguageChange = async (langCode) => {
    setSelectedLanguage(langCode);
    setTranslationError('');
    if (!langCode) {
      setTranslations([]);
      return;
    }
    setIsTranslating(true);
    try {
      const simplifiedTexts = clauses.map((c) => c.simplified);
      const result = await translateClauses(simplifiedTexts, langCode);
      setTranslations(result.translations || []);
    } catch (err) {
      setTranslationError('Translation failed. Please try again.');
      setTranslations([]);
    } finally {
      setIsTranslating(false);
    }
  };

  const handleDownload = () => {
    const exportData = {
      generated_at: formatDate(),
      summary: {
        total_clauses: totalClauses,
        entities_preserved: preservedCount,
        risky_clauses: riskyCount,
        total_risks: totalRisks,
      },
      clauses,
      document_risk_summary,
      document_metrics,
    };
    downloadJSON(exportData, `legal-analysis-${Date.now()}.json`);
  };

  const activeLang = TRANSLATION_LANGUAGES.find((l) => l.code === selectedLanguage);
  const translationLabel = activeLang ? `${activeLang.name} (${activeLang.native})` : 'Translation';

  return (
    <div className="max-w-5xl mx-auto space-y-6 fade-in">
      {/* Results Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Analysis Complete</h2>
          <p className="text-gray-500 text-sm mt-1">
            {totalClauses} clauses analyzed • {formatDate()}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button onClick={handleDownload} className="btn-secondary flex items-center gap-2 text-sm">
            <Download className="w-4 h-4" />
            Export JSON
          </button>
          <button onClick={onReset} className="btn-secondary flex items-center gap-2 text-sm">
            <RefreshCw className="w-4 h-4" />
            New Document
          </button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 stagger-children">
        <StatCard
          icon={<FileText className="w-6 h-6 text-blue-500" />}
          label="Total Clauses"
          value={totalClauses}
          color="blue"
        />
        <StatCard
          icon={<CheckCircle className="w-6 h-6 text-green-500" />}
          label="Entities Preserved"
          value={`${preservedCount}/${totalClauses}`}
          color="green"
          subtext={`${Math.round((preservedCount / Math.max(totalClauses, 1)) * 100)}% accuracy`}
        />
        <StatCard
          icon={<AlertTriangle className="w-6 h-6 text-orange-500" />}
          label="Risky Clauses"
          value={riskyCount}
          color="orange"
          subtext={riskyCount > 0 ? 'Review required' : 'All clear'}
        />
        <StatCard
          icon={<Shield className="w-6 h-6 text-red-500" />}
          label="Total Risk Items"
          value={totalRisks}
          color="red"
          subtext={totalRisks === 0 ? 'No risks found' : 'See summary →'}
        />
      </div>

      {/* Tab Navigation */}
      <div className="flex bg-gray-100 rounded-xl p-1 w-full sm:w-auto">
        <button
          onClick={() => setActiveView('clauses')}
          className={`flex-1 sm:flex-none px-6 py-2.5 rounded-lg text-sm font-medium transition-all ${
            activeView === 'clauses' ? 'tab-active' : 'tab-inactive'
          }`}
        >
          Clauses ({totalClauses})
        </button>
        <button
          onClick={() => setActiveView('risks')}
          className={`flex-1 sm:flex-none px-6 py-2.5 rounded-lg text-sm font-medium transition-all ${
            activeView === 'risks' ? 'tab-active' : 'tab-inactive'
          }`}
        >
          Risk Summary ({document_risk_summary.length})
        </button>
        <button
          onClick={() => setActiveView('metrics')}
          className={`flex-1 sm:flex-none px-6 py-2.5 rounded-lg text-sm font-medium transition-all ${
            activeView === 'metrics' ? 'tab-active' : 'tab-inactive'
          }`}
        >
          Metrics
        </button>
      </div>

      {/* Clauses View */}
      {activeView === 'clauses' && (
        <div className="space-y-4">
          {/* Expand/Collapse all */}
          <div className="flex items-center justify-between">
            <p className="text-sm text-gray-500">{totalClauses} clause(s) identified in document</p>
            <button
              onClick={() => setExpandAll(!expandAll)}
              className="flex items-center gap-1.5 text-sm text-primary-600 hover:text-primary-700 font-medium"
            >
              {expandAll ? (
                <>
                  <ChevronUp className="w-4 h-4" /> Collapse All
                </>
              ) : (
                <>
                  <ChevronDown className="w-4 h-4" /> Expand All
                </>
              )}
            </button>
          </div>

          {/* Translation language pills */}
          <div className="flex flex-wrap items-center gap-2 p-3 bg-gray-50 border border-gray-100 rounded-xl">
            <div className="flex items-center gap-1.5 text-xs font-medium text-gray-500 mr-1">
              <Globe className="w-3.5 h-3.5" />
              Translate to:
            </div>
            <button
              onClick={() => handleLanguageChange('')}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                selectedLanguage === ''
                  ? 'bg-gray-200 text-gray-800 ring-1 ring-gray-300'
                  : 'bg-white border border-gray-200 text-gray-500 hover:border-gray-300 hover:text-gray-700'
              }`}
            >
              None
            </button>
            {TRANSLATION_LANGUAGES.map((lang) => (
              <button
                key={lang.code}
                onClick={() => handleLanguageChange(lang.code)}
                disabled={isTranslating}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all disabled:opacity-50 ${
                  selectedLanguage === lang.code
                    ? 'bg-primary-600 text-white shadow-sm'
                    : 'bg-white border border-gray-200 text-gray-600 hover:border-primary-300 hover:text-primary-600'
                }`}
              >
                {lang.name}
                <span className="ml-1 opacity-70">{lang.native}</span>
              </button>
            ))}
            {isTranslating && (
              <span className="flex items-center gap-1.5 text-xs text-primary-600 ml-1">
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                Translating…
              </span>
            )}
            {translationError && (
              <span className="text-xs text-red-500">{translationError}</span>
            )}
          </div>

          {clauses.length === 0 ? (
            <EmptyState message="No clauses were identified in this document." />
          ) : (
            <div className="space-y-4 stagger-children">
              {clauses.map((clause, index) => (
                <ClauseCard
                  key={index}
                  clause={clause}
                  index={index}
                  forceExpanded={expandAll}
                  translationText={translations[index] || ''}
                  translationLabel={translationLabel}
                />
              ))}
            </div>
          )}
        </div>
      )}

      {/* Risks View */}
      {activeView === 'risks' && (
        <RiskSummary risks={document_risk_summary} totalRisks={totalRisks} />
      )}

      {/* Metrics View */}
      {activeView === 'metrics' && (
        <MetricsPanel clauses={clauses} documentMetrics={document_metrics} />
      )}
    </div>
  );
}

function StatCard({ icon, label, value, color, subtext }) {
  const colorMap = {
    blue: 'border-blue-100 bg-blue-50',
    green: 'border-green-100 bg-green-50',
    orange: 'border-orange-100 bg-orange-50',
    red: 'border-red-100 bg-red-50',
  };

  return (
    <div className={`rounded-xl border p-4 ${colorMap[color]}`}>
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1">
          <p className="text-xs font-medium text-gray-500 mb-1">{label}</p>
          <p className="text-2xl font-bold text-gray-800">{value}</p>
          {subtext && <p className="text-xs text-gray-500 mt-1">{subtext}</p>}
        </div>
        <div className="flex-shrink-0">{icon}</div>
      </div>
    </div>
  );
}

function EmptyState({ message }) {
  return (
    <div className="text-center py-16 text-gray-400">
      <FileText className="w-12 h-12 mx-auto mb-3 text-gray-300" />
      <p className="text-gray-500">{message}</p>
    </div>
  );
}
