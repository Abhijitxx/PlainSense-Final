import { useState, useEffect } from 'react';
import { ChevronDown, ChevronUp, CheckCircle, XCircle, AlertTriangle } from 'lucide-react';
import { wordCount } from '../utils/helpers';

export default function ClauseCard({ clause, index, forceExpanded, translationText = '', translationLabel = 'Translation' }) {
  const [isExpanded, setIsExpanded] = useState(false);

  useEffect(() => {
    setIsExpanded(forceExpanded);
  }, [forceExpanded]);

  const hasRisks = clause.risks && clause.risks.length > 0;
  const effectiveTranslation = translationText || clause.translation || '';
  const hasTranslation = effectiveTranslation.trim().length > 0;
  // Determine how many columns to show
  const colCount = hasTranslation ? 3 : 2;

  return (
    <div
      className={`bg-white rounded-xl border shadow-sm transition-all duration-200 overflow-hidden ${
        hasRisks ? 'border-orange-200 hover:border-orange-300' : 'border-gray-100 hover:border-gray-200'
      }`}
    >
      {/* Card Header */}
      <div
        className={`flex items-center justify-between p-4 cursor-pointer transition-colors ${
          isExpanded ? 'bg-gray-50 border-b border-gray-100' : 'hover:bg-gray-50'
        }`}
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <div className="flex items-center gap-3 flex-1 min-w-0">
          <div className={`flex-shrink-0 w-8 h-8 rounded-lg flex items-center justify-center text-xs font-bold ${
            hasRisks ? 'bg-orange-100 text-orange-700' : 'bg-primary-100 text-primary-700'
          }`}>
            {index + 1}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm text-gray-700 truncate font-medium">
              {clause.simplified
                ? clause.simplified.substring(0, 130) + (clause.simplified.length > 130 ? '...' : '')
                : clause.original.substring(0, 130) + '...'}
            </p>
            <div className="flex items-center gap-3 mt-1">
              <span className="text-xs text-gray-400">{wordCount(clause.original)} words</span>
              {hasRisks && (
                <span className="text-xs font-medium text-orange-600">
                  {clause.risks.length} risk{clause.risks.length > 1 ? 's' : ''}
                </span>
              )}
              {hasTranslation && (
                <span className="text-xs text-blue-500 font-medium">Translation included</span>
              )}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2 flex-shrink-0 ml-3">
          <EntityBadge preserved={clause.entities_preserved} />
          {isExpanded
            ? <ChevronUp className="w-4 h-4 text-gray-400" />
            : <ChevronDown className="w-4 h-4 text-gray-400" />}
        </div>
      </div>

      {/* Expanded Content */}
      {isExpanded && (
        <div className="p-5 space-y-5">

          {/* Side-by-side panels */}
          <div className={`grid gap-4 ${
            colCount === 3 ? 'grid-cols-1 lg:grid-cols-3' : 'grid-cols-1 lg:grid-cols-2'
          }`}>

            {/* Panel 1 — Original Legal Text */}
            <Panel
              label="Original Legal Text"
              labelColor="text-gray-600"
              borderColor="border-gray-200"
              bgColor="bg-gray-50"
              headerBg="bg-gray-100"
            >
              <p className="text-sm text-gray-700 leading-relaxed font-mono whitespace-pre-wrap">
                {clause.original}
              </p>
            </Panel>

            {/* Panel 2 — Simplified */}
            <Panel
              label="Plain English"
              labelColor="text-green-700"
              borderColor="border-green-200"
              bgColor="bg-green-50"
              headerBg="bg-green-100"
            >
              <p className="text-sm text-gray-800 leading-relaxed">
                {clause.simplified}
              </p>
            </Panel>

            {/* Panel 3 — Translation (only if present) */}
            {hasTranslation && (
              <Panel
                label={translationLabel}
                labelColor="text-blue-700"
                borderColor="border-blue-200"
                bgColor="bg-blue-50"
                headerBg="bg-blue-100"
              >
                <p className="text-sm text-gray-800 leading-relaxed">
                  {effectiveTranslation}
                </p>
              </Panel>
            )}
          </div>

          {/* Risks */}
          {hasRisks && (
            <div className="space-y-2">
              <h4 className="text-sm font-semibold text-gray-700 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-orange-500" />
                Clause-Level Risks
              </h4>
              <div className="space-y-2">
                {clause.risks.map((risk, i) => (
                  <div
                    key={i}
                    className="flex items-start gap-2.5 p-3 bg-orange-50 border border-orange-100 rounded-lg"
                  >
                    <AlertTriangle className="w-4 h-4 text-orange-500 flex-shrink-0 mt-0.5" />
                    <p className="text-sm text-orange-800 leading-relaxed">{risk}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Entity Preservation Footer */}
          <div className="pt-2 border-t border-gray-100">
            <EntityDetail preserved={clause.entities_preserved} />
          </div>
        </div>
      )}
    </div>
  );
}

function Panel({ label, labelColor, borderColor, bgColor, headerBg, children }) {
  return (
    <div className={`rounded-xl border ${borderColor} overflow-hidden flex flex-col`}>
      <div className={`px-4 py-2 ${headerBg} border-b ${borderColor}`}>
        <span className={`text-xs font-semibold uppercase tracking-wide ${labelColor}`}>{label}</span>
      </div>
      <div className={`${bgColor} p-4 flex-1`}>
        {children}
      </div>
    </div>
  );
}

function EntityBadge({ preserved }) {
  if (preserved) {
    return (
      <span className="badge-success text-xs">
        <CheckCircle className="w-3 h-3" />
        Entities OK
      </span>
    );
  }
  return (
    <span className="badge-danger text-xs">
      <XCircle className="w-3 h-3" />
      Check Entities
    </span>
  );
}

function EntityDetail({ preserved }) {
  return (
    <div className={`flex items-center gap-2 text-xs ${preserved ? 'text-green-600' : 'text-red-500'}`}>
      {preserved ? (
        <>
          <CheckCircle className="w-3.5 h-3.5" />
          <span>All entities (names, amounts, dates) are preserved in the simplified version.</span>
        </>
      ) : (
        <>
          <XCircle className="w-3.5 h-3.5" />
          <span>Some entities may have been altered during simplification. Verify against the original.</span>
        </>
      )}
    </div>
  );
}
