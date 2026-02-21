import { Shield, AlertTriangle, CheckCircle, Info } from 'lucide-react';
import { getRiskSeverityClass } from '../utils/helpers';

export default function RiskSummary({ risks, totalRisks }) {
  if (!risks || risks.length === 0) {
    return (
      <div className="card text-center py-16">
        <CheckCircle className="w-16 h-16 text-green-400 mx-auto mb-4" />
        <h3 className="text-xl font-bold text-gray-700 mb-2">No Significant Risks Found</h3>
        <p className="text-gray-500 max-w-md mx-auto">
          The document analysis didn't identify major red flags. 
          However, we always recommend consulting a legal professional before signing.
        </p>
      </div>
    );
  }

  // Separate high-priority risks
  const highRisks = risks.filter(r =>
    r.toLowerCase().includes('high') ||
    r.toLowerCase().includes('alert')
  );
  const otherRisks = risks.filter(r => !highRisks.includes(r));

  return (
    <div className="space-y-6 fade-in">
      {/* Summary Header */}
      <div className={`rounded-xl p-5 border-2 ${
        highRisks.length > 0
          ? 'bg-red-50 border-red-200'
          : 'bg-yellow-50 border-yellow-200'
      }`}>
        <div className="flex items-start gap-3">
          <div className={`flex-shrink-0 p-2 rounded-lg ${
            highRisks.length > 0 ? 'bg-red-100' : 'bg-yellow-100'
          }`}>
            <Shield className={`w-6 h-6 ${
              highRisks.length > 0 ? 'text-red-600' : 'text-yellow-600'
            }`} />
          </div>
          <div>
            <h3 className={`font-bold text-lg ${
              highRisks.length > 0 ? 'text-red-800' : 'text-yellow-800'
            }`}>
              Document Risk Analysis
            </h3>
            <p className={`text-sm mt-1 ${
              highRisks.length > 0 ? 'text-red-600' : 'text-yellow-600'
            }`}>
              {totalRisks} total risk item{totalRisks !== 1 ? 's' : ''} identified across all clauses
              {highRisks.length > 0 && ` • ${highRisks.length} high-priority`}
            </p>
          </div>
        </div>
      </div>

      {/* High Priority Risks */}
      {highRisks.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <div className="w-1 h-5 bg-red-500 rounded-full"></div>
            <h4 className="font-semibold text-red-700 text-sm uppercase tracking-wide">
              High Priority Risks
            </h4>
          </div>
          <div className="space-y-2">
            {highRisks.map((risk, i) => (
              <RiskItem key={i} risk={risk} severity="high" />
            ))}
          </div>
        </div>
      )}

      {/* Other Risks */}
      {otherRisks.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <div className="w-1 h-5 bg-yellow-500 rounded-full"></div>
            <h4 className="font-semibold text-yellow-700 text-sm uppercase tracking-wide">
              Additional Findings
            </h4>
          </div>
          <div className="space-y-2">
            {otherRisks.map((risk, i) => (
              <RiskItem key={i} risk={risk} severity="medium" />
            ))}
          </div>
        </div>
      )}

      {/* Disclaimer */}
      <div className="bg-gray-50 border border-gray-200 rounded-xl p-4">
        <div className="flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-gray-400 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-gray-600 space-y-1">
            <p className="font-medium text-gray-700">Important Disclaimer</p>
            <p>
              This AI-generated risk analysis is for informational purposes only and does not 
              constitute legal advice. Always consult with a qualified legal professional before 
              making any decisions based on this analysis.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

function RiskItem({ risk, severity }) {
  const isHighSeverity = severity === 'high' ||
    risk.toLowerCase().includes('[high]');

  const bgClass = isHighSeverity
    ? 'bg-red-50 border-red-200 text-red-800'
    : 'bg-yellow-50 border-yellow-100 text-yellow-800';

  const Icon = isHighSeverity ? AlertTriangle : Info;
  const iconColor = isHighSeverity ? 'text-red-500' : 'text-yellow-500';

  return (
    <div className={`flex items-start gap-3 p-4 rounded-xl border ${bgClass}`}>
      <Icon className={`w-4 h-4 flex-shrink-0 mt-0.5 ${iconColor}`} />
      <p className="text-sm leading-relaxed">{risk}</p>
    </div>
  );
}
