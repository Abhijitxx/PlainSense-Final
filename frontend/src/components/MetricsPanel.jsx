import { useState } from 'react';
import {
  BarChart2, TrendingDown, TrendingUp, Download,
  BookOpen, Shield, AlertTriangle, Zap, ChevronDown, ChevronUp,
} from 'lucide-react';

// ═══════════════════════════════════════════════════════════════════════════
//  Shared primitives
// ═══════════════════════════════════════════════════════════════════════════

function delta(value, invert = false) {
  const isGood = invert ? value < 0 : value > 0;
  if (Math.abs(value) < 0.05) return { cls: 'text-gray-400', icon: null };
  return isGood
    ? { cls: 'text-emerald-600', icon: <TrendingDown className="w-3.5 h-3.5 inline" /> }
    : { cls: 'text-red-500',     icon: <TrendingUp   className="w-3.5 h-3.5 inline" /> };
}

function Pill({ value, suffix = '', invert = false, decimals = 1 }) {
  const d = delta(value, invert);
  const sign = value > 0 ? '+' : '';
  return (
    <span className={`text-xs font-semibold ml-1 ${d.cls}`}>
      {d.icon} {sign}{Number(value).toFixed(decimals)}{suffix}
    </span>
  );
}

function MetricRow({ label, original, simplified, d, suffix = '', invert = false, help }) {
  return (
    <tr className="border-b border-gray-100 hover:bg-gray-50 transition-colors">
      <td className="py-2.5 pr-3 text-sm text-gray-700 font-medium whitespace-nowrap">
        {label}
        {help && <span className="ml-1 text-xs text-gray-400 cursor-help" title={help}>(?)</span>}
      </td>
      <td className="py-2.5 px-3 text-sm text-gray-500 text-right tabular-nums">
        {Number(original).toFixed(1)}{suffix}
      </td>
      <td className="py-2.5 px-3 text-sm text-gray-900 font-semibold text-right tabular-nums">
        {Number(simplified).toFixed(1)}{suffix}
      </td>
      <td className="py-2.5 pl-3 text-right tabular-nums">
        <Pill value={d} suffix={suffix} invert={invert} />
      </td>
    </tr>
  );
}

function TableHead() {
  return (
    <thead>
      <tr className="border-b-2 border-gray-200">
        <th className="py-2 pr-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">Metric</th>
        <th className="py-2 px-3 text-right text-xs font-semibold text-gray-500 uppercase tracking-wide">Original</th>
        <th className="py-2 px-3 text-right text-xs font-semibold text-gray-500 uppercase tracking-wide">Simplified</th>
        <th className="py-2 pl-3 text-right text-xs font-semibold text-gray-500 uppercase tracking-wide">Δ</th>
      </tr>
    </thead>
  );
}

function Bar({ value, max = 100, color = 'bg-emerald-500' }) {
  const pct = Math.min(100, Math.max(0, (value / max) * 100));
  return (
    <div className="w-full bg-gray-200 rounded-full h-2 mt-1">
      <div className={`h-2 rounded-full ${color} transition-all duration-500`} style={{ width: `${pct}%` }} />
    </div>
  );
}

function StatCard({ label, value, sub, color = 'text-gray-900', help }) {
  return (
    <div className="rounded-xl border border-gray-200 bg-white p-4">
      <p className="text-xs text-gray-500 font-medium mb-1">
        {label}
        {help && <span className="ml-1 text-gray-400 cursor-help" title={help}>(?)</span>}
      </p>
      <p className={`text-2xl font-bold ${color}`}>{value}</p>
      {sub && <p className="text-xs text-gray-400 mt-0.5">{sub}</p>}
    </div>
  );
}

function ModuleHeader({ icon: Icon, color, title, subtitle, open, onToggle }) {
  return (
    <button
      onClick={onToggle}
      className="w-full flex items-center justify-between p-4 bg-white rounded-t-xl border border-gray-200 hover:bg-gray-50 transition-colors text-left"
    >
      <div className="flex items-center gap-3">
        <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${color}`}>
          <Icon className="w-4 h-4 text-white" />
        </div>
        <div>
          <p className="text-sm font-bold text-gray-900">{title}</p>
          <p className="text-xs text-gray-500">{subtitle}</p>
        </div>
      </div>
      {open ? <ChevronUp className="w-4 h-4 text-gray-400" /> : <ChevronDown className="w-4 h-4 text-gray-400" />}
    </button>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
//  MODULE 1 — Simplification Quality
// ═══════════════════════════════════════════════════════════════════════════

function Module1({ m }) {
  const [open, setOpen] = useState(true);
  return (
    <div className="rounded-xl border border-gray-200 overflow-hidden shadow-sm">
      <ModuleHeader
        icon={BookOpen} color="bg-blue-500"
        title="Module 1 — Simplification Quality"
        subtitle="Readability indices + semantic similarity (TF-IDF cosine)"
        open={open} onToggle={() => setOpen(o => !o)}
      />
      {open && (
        <div className="p-5 bg-white border-t border-gray-200 space-y-6">

          {/* Score cards row */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <StatCard
              label="FRE (simplified)"
              value={Number(m.doc_fre_simplified).toFixed(1)}
              sub={`from ${Number(m.doc_fre_original).toFixed(1)} · higher=easier`}
              color={m.doc_fre_simplified > m.doc_fre_original ? 'text-emerald-600' : 'text-red-500'}
              help="Flesch Reading Ease: 0–100. >60 is plain English, <30 is very difficult."
            />
            <StatCard
              label="FKGL (simplified)"
              value={Number(m.doc_fkgl_simplified).toFixed(1)}
              sub={`from ${Number(m.doc_fkgl_original).toFixed(1)} · US grade level`}
              color={m.doc_fkgl_simplified < m.doc_fkgl_original ? 'text-emerald-600' : 'text-red-500'}
              help="Flesch-Kincaid Grade Level. Lower = simpler. Target ≤8 for general audience."
            />
            <StatCard
              label="Semantic Similarity"
              value={Number(m.avg_semantic_similarity).toFixed(3)}
              sub={`min ${Number(m.min_semantic_similarity).toFixed(3)} · σ ${Number(m.std_semantic_similarity).toFixed(3)}`}
              color={m.avg_semantic_similarity >= 0.4 ? 'text-emerald-600' : 'text-amber-600'}
              help="TF-IDF cosine similarity between original and simplified. 1.0 = identical vocabulary. 0.3–0.7 is expected after simplification."
            />
            <StatCard
              label="Jargon Reduced"
              value={`${Number(m.overall_jargon_reduction_pct).toFixed(1)}%`}
              sub={`${m.total_jargon_original} → ${m.total_jargon_simplified} terms`}
              color={m.overall_jargon_reduction_pct >= 30 ? 'text-emerald-600' : 'text-gray-700'}
            />
          </div>

          {/* Readability table */}
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <TableHead />
              <tbody>
                <MetricRow label="FRE" help="Flesch Reading Ease (0–100, higher = easier)"
                  original={m.doc_fre_original} simplified={m.doc_fre_simplified} d={m.doc_fre_improvement} />
                <MetricRow label="FKGL" help="Flesch-Kincaid Grade Level (lower = simpler)"
                  original={m.doc_fkgl_original} simplified={m.doc_fkgl_simplified} d={m.doc_fkgl_reduction} invert />
                <MetricRow label="GFI" help="Gunning Fog Index — years of formal education needed"
                  original={m.doc_gfi_original} simplified={m.doc_gfi_simplified} d={m.doc_gfi_reduction} invert />
                <MetricRow label="SMOG" help="SMOG Index — grade level based on polysyllabic words"
                  original={m.doc_smog_original} simplified={m.doc_smog_simplified} d={m.doc_smog_reduction} invert />
                <MetricRow label="CLI" help="Coleman-Liau Index — based on characters per word"
                  original={m.doc_cli_original} simplified={m.doc_cli_simplified} d={m.doc_cli_reduction} invert />
                <MetricRow label="ASL" help="Average Sentence Length (words)"
                  original={m.doc_asl_original} simplified={m.doc_asl_simplified} d={m.doc_asl_reduction} invert />
                <MetricRow label="ASW" help="Average Syllables per Word"
                  original={m.doc_asw_original} simplified={m.doc_asw_simplified} d={m.doc_asw_reduction} invert />
              </tbody>
            </table>
          </div>

          {/* Semantic similarity bar */}
          <div>
            <div className="flex justify-between text-xs text-gray-500 mb-1">
              <span className="font-medium">Avg Semantic Similarity (TF-IDF cosine)</span>
              <span>{Number(m.avg_semantic_similarity).toFixed(3)}</span>
            </div>
            <Bar value={m.avg_semantic_similarity * 100} max={100}
              color={m.avg_semantic_similarity >= 0.4 ? 'bg-blue-500' : 'bg-amber-400'} />
            <p className="text-xs text-gray-400 mt-1">
              Expected range after simplification: 0.30–0.75 · 1.0 = no change · 0.0 = completely different vocabulary
            </p>
          </div>

          {/* Per-clause averages */}
          <div className="text-xs text-gray-500 bg-gray-50 rounded-lg p-3 space-y-1">
            <p className="font-semibold text-gray-600">Per-clause averages ({m.total_clauses} clauses)</p>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-x-8 gap-y-1 mt-2">
              <span>FRE improvement: <strong className="text-gray-700">{Number(m.avg_fre_improvement).toFixed(2)}</strong></span>
              <span>FKGL reduction: <strong className="text-gray-700">{Number(m.avg_fkgl_reduction).toFixed(2)}</strong></span>
              <span>GFI reduction: <strong className="text-gray-700">{Number(m.avg_gfi_reduction).toFixed(2)}</strong></span>
              <span>Compression: <strong className="text-gray-700">{Number(m.avg_compression_ratio).toFixed(3)}</strong></span>
              <span>Jargon reduced: <strong className="text-gray-700">{Number(m.avg_jargon_reduction_pct).toFixed(1)}%</strong></span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
//  MODULE 2 — Entity Preservation
// ═══════════════════════════════════════════════════════════════════════════

function Module2({ m }) {
  const [open, setOpen] = useState(true);
  const recall    = m.avg_entity_recall    ?? 0;
  const numericAcc = m.avg_numeric_accuracy_pct ?? 0;
  const epRate    = m.entity_preservation_rate ?? 0;

  return (
    <div className="rounded-xl border border-gray-200 overflow-hidden shadow-sm">
      <ModuleHeader
        icon={Shield} color="bg-emerald-500"
        title="Module 2 — Entity Preservation"
        subtitle="Names, money, dates, obligations, percentages"
        open={open} onToggle={() => setOpen(o => !o)}
      />
      {open && (
        <div className="p-5 bg-white border-t border-gray-200 space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <StatCard
              label="Entity Recall"
              value={`${Number(recall * 100).toFixed(1)}%`}
              sub="avg fraction of entities found"
              color={recall >= 0.8 ? 'text-emerald-600' : 'text-red-500'}
              help="Fraction of all named entities (parties, dates, money, %) preserved in simplified text."
            />
            <StatCard
              label="Numeric Accuracy"
              value={`${Number(numericAcc).toFixed(1)}%`}
              sub="money / % / dates / durations"
              color={numericAcc >= 90 ? 'text-emerald-600' : 'text-amber-600'}
              help="% of numeric values (amounts, percentages, dates, obligation durations) preserved exactly."
            />
            <StatCard
              label="Full Preservation Rate"
              value={`${Number(epRate).toFixed(1)}%`}
              sub="clauses with no entity loss"
              color={epRate >= 80 ? 'text-emerald-600' : 'text-red-500'}
            />
          </div>

          <div>
            <div className="flex justify-between text-xs text-gray-500 mb-1">
              <span className="font-medium">Entity Recall</span>
              <span>{Number(recall * 100).toFixed(1)}%</span>
            </div>
            <Bar value={recall * 100}
              color={recall >= 0.8 ? 'bg-emerald-500' : recall >= 0.6 ? 'bg-amber-400' : 'bg-red-500'} />
          </div>

          <div>
            <div className="flex justify-between text-xs text-gray-500 mb-1">
              <span className="font-medium">Numeric Accuracy</span>
              <span>{Number(numericAcc).toFixed(1)}%</span>
            </div>
            <Bar value={numericAcc}
              color={numericAcc >= 90 ? 'bg-emerald-500' : numericAcc >= 70 ? 'bg-amber-400' : 'bg-red-500'} />
          </div>

          <p className="text-xs text-gray-400 leading-relaxed">
            Entity recall uses substring matching against regex-extracted names, money amounts, percentages, and dates.
            A stricter evaluation using spaCy NER is recommended for camera-ready submission.
          </p>
        </div>
      )}
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
//  MODULE 3 — Risk Detection
// ═══════════════════════════════════════════════════════════════════════════

function Module3({ m }) {
  const [open, setOpen] = useState(true);
  const p  = m.avg_risk_precision ?? 0;
  const r  = m.avg_risk_recall    ?? 0;
  const f1 = m.avg_risk_f1        ?? 0;

  return (
    <div className="rounded-xl border border-gray-200 overflow-hidden shadow-sm">
      <ModuleHeader
        icon={AlertTriangle} color="bg-amber-500"
        title="Module 3 — Risk Detection"
        subtitle="Precision · Recall · F1 (heuristic ground-truth)"
        open={open} onToggle={() => setOpen(o => !o)}
      />
      {open && (
        <div className="p-5 bg-white border-t border-gray-200 space-y-5">
          <div className="grid grid-cols-3 gap-3">
            <StatCard label="Precision" value={Number(p).toFixed(3)}
              color={p >= 0.7 ? 'text-emerald-600' : 'text-amber-600'}
              help="TP / (TP+FP): fraction of detected risks that are genuine (per heuristic keywords)." />
            <StatCard label="Recall" value={Number(r).toFixed(3)}
              color={r >= 0.7 ? 'text-emerald-600' : 'text-amber-600'}
              help="TP / (TP+FN): fraction of true risk clauses that were detected." />
            <StatCard label="F1 Score" value={Number(f1).toFixed(3)}
              color={f1 >= 0.7 ? 'text-emerald-600' : 'text-amber-600'}
              help="Harmonic mean of Precision and Recall." />
          </div>

          <div>
            <div className="flex justify-between text-xs text-gray-500 mb-1">
              <span className="font-medium">F1 Score</span>
              <span>{Number(f1).toFixed(3)}</span>
            </div>
            <Bar value={f1 * 100}
              color={f1 >= 0.7 ? 'bg-amber-500' : f1 >= 0.4 ? 'bg-amber-300' : 'bg-red-400'} />
          </div>

          <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 text-xs text-amber-800 space-y-1">
            <p className="font-semibold">⚠ Heuristic ground-truth (automated evaluation only)</p>
            <p>
              Ground-truth is computed using a curated set of 36 legal risk signal phrases
              (penalty, terminate, indemnify, arbitration, compound, etc.).
              A clause is labelled "risk" if it contains ≥1 keyword.
            </p>
            <p>
              For camera-ready submission, replace with expert-annotated labels (IAA κ ≥ 0.7 recommended).
              BLEU and ChrF translation metrics require reference translations — use human eval scaffold.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
//  MODULE 4 — System Performance
// ═══════════════════════════════════════════════════════════════════════════

function Module4({ m }) {
  const [open, setOpen] = useState(true);
  // gemini-2.5-flash pricing: $0.15/1M input tokens, $0.60/1M output tokens (as of 2025)
  const inputCost  = ((m.total_tokens_original  ?? 0) / 1_000_000) * 0.15;
  const outputCost = ((m.total_tokens_simplified ?? 0) / 1_000_000) * 0.60;
  const totalCost  = inputCost + outputCost;

  return (
    <div className="rounded-xl border border-gray-200 overflow-hidden shadow-sm">
      <ModuleHeader
        icon={Zap} color="bg-violet-500"
        title="Module 4 — System Performance"
        subtitle="Latency · token usage · estimated cost (gemini-2.5-flash)"
        open={open} onToggle={() => setOpen(o => !o)}
      />
      {open && (
        <div className="p-5 bg-white border-t border-gray-200 space-y-5">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <StatCard
              label="Total Latency"
              value={`${Number(m.total_latency_ms ?? 0).toFixed(0)} ms`}
              sub="wall-clock (batch call)"
              color="text-violet-600"
            />
            <StatCard
              label="Avg per Clause"
              value={`${Number(m.avg_latency_per_clause_ms ?? 0).toFixed(0)} ms`}
              sub={`across ${m.total_clauses} clauses`}
              color="text-violet-600"
            />
            <StatCard
              label="Total Tokens"
              value={((m.total_tokens_original ?? 0) + (m.total_tokens_simplified ?? 0)).toLocaleString()}
              sub={`in ${(m.total_tokens_original ?? 0).toLocaleString()} · out ${(m.total_tokens_simplified ?? 0).toLocaleString()}`}
              help="Estimated using words × 1.3 heuristic (GPT/Gemini average)."
            />
            <StatCard
              label="Est. Cost (USD)"
              value={`$${totalCost.toFixed(5)}`}
              sub="gemini-2.5-flash pricing"
              color={totalCost < 0.001 ? 'text-emerald-600' : 'text-gray-700'}
              help="$0.15/1M input + $0.60/1M output tokens. Batch discount not applied."
            />
          </div>

          <div className="text-xs text-gray-500 bg-gray-50 rounded-lg p-3 space-y-1">
            <p className="font-semibold text-gray-600">Document word counts</p>
            <div className="grid grid-cols-2 gap-x-8 mt-1">
              <span>Original: <strong className="text-gray-700">{(m.total_words_original ?? 0).toLocaleString()} words</strong></span>
              <span>Simplified: <strong className="text-gray-700">{(m.total_words_simplified ?? 0).toLocaleString()} words</strong></span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
//  Per-Clause Breakdown
// ═══════════════════════════════════════════════════════════════════════════

function ClauseBreakdown({ clauses }) {
  const [open, setOpen] = useState(false);
  if (!clauses?.length) return null;
  return (
    <div className="rounded-xl border border-gray-200 overflow-hidden shadow-sm">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center justify-between p-4 bg-white hover:bg-gray-50 transition-colors text-left"
      >
        <div className="flex items-center gap-2">
          <BarChart2 className="w-4 h-4 text-gray-500" />
          <span className="text-sm font-semibold text-gray-700">Per-Clause Breakdown</span>
        </div>
        {open ? <ChevronUp className="w-4 h-4 text-gray-400" /> : <ChevronDown className="w-4 h-4 text-gray-400" />}
      </button>
      {open && (
        <div className="overflow-x-auto border-t border-gray-200">
          <table className="w-full text-xs">
            <thead>
              <tr className="bg-gray-50 border-b border-gray-200">
                <th className="py-2 px-3 text-left text-gray-500 font-semibold">#</th>
                <th className="py-2 px-3 text-right text-gray-500 font-semibold">FRE↑</th>
                <th className="py-2 px-3 text-right text-gray-500 font-semibold">FKGL↓</th>
                <th className="py-2 px-3 text-right text-gray-500 font-semibold">Sim</th>
                <th className="py-2 px-3 text-right text-gray-500 font-semibold">Ent%</th>
                <th className="py-2 px-3 text-right text-gray-500 font-semibold">RiskF1</th>
                <th className="py-2 px-3 text-right text-gray-500 font-semibold" title="Batch wall-clock time ÷ clause count. All clauses processed in a single API call.">batch÷n ms</th>
              </tr>
            </thead>
            <tbody>
              {clauses.map((c, i) => {
                const mx = c.metrics;
                if (!mx) return null;
                return (
                  <tr key={i} className="border-b border-gray-100 hover:bg-gray-50">
                    <td className="py-2 px-3 text-gray-500 font-medium">{i + 1}</td>
                    <td className={`py-2 px-3 text-right tabular-nums ${mx.fre_improvement > 0 ? 'text-emerald-600' : 'text-red-500'}`}>
                      {Number(mx.fre_simplified).toFixed(1)}
                    </td>
                    <td className={`py-2 px-3 text-right tabular-nums ${mx.fkgl_reduction > 0 ? 'text-emerald-600' : 'text-red-500'}`}>
                      {Number(mx.fkgl_simplified).toFixed(1)}
                    </td>
                    <td className={`py-2 px-3 text-right tabular-nums ${mx.semantic_similarity >= 0.35 ? 'text-blue-600' : 'text-amber-600'}`}>
                      {Number(mx.semantic_similarity).toFixed(3)}
                    </td>
                    <td className={`py-2 px-3 text-right tabular-nums ${mx.entity_recall >= 0.8 ? 'text-emerald-600' : 'text-red-500'}`}>
                      {Number(mx.entity_recall * 100).toFixed(0)}%
                    </td>
                    <td className={`py-2 px-3 text-right tabular-nums ${mx.risk_f1 >= 0.7 ? 'text-amber-600' : 'text-gray-500'}`}>
                      {Number(mx.risk_f1).toFixed(2)}
                    </td>
                    <td className="py-2 px-3 text-right tabular-nums text-gray-400">
                      {Number(mx.processing_time_ms).toFixed(0)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
//  CSV Export
// ═══════════════════════════════════════════════════════════════════════════

function exportCSV(documentMetrics, clauses) {
  const docRows = Object.entries(documentMetrics)
    .map(([k, v]) => `${k},${v}`)
    .join('\n');

  const clauseHeader = [
    'clause_idx',
    'fre_original','fre_simplified','fre_improvement',
    'fkgl_original','fkgl_simplified','fkgl_reduction',
    'gfi_original','gfi_simplified','gfi_reduction',
    'smog_original','smog_simplified','smog_reduction',
    'cli_original','cli_simplified','cli_reduction',
    'asl_original','asl_simplified',
    'asw_original','asw_simplified',
    'ttr_original','ttr_simplified',
    'semantic_similarity',
    'compression_ratio','jargon_count_original','jargon_count_simplified','jargon_reduction_pct',
    'entities_preserved','entity_recall','numeric_accuracy_pct',
    'risk_precision','risk_recall','risk_f1',
    'processing_time_ms','estimated_tokens_original','estimated_tokens_simplified',
  ].join(',');

  const clauseRows = clauses.map((c, i) => {
    const m = c.metrics || {};
    return [
      i + 1,
      m.fre_original, m.fre_simplified, m.fre_improvement,
      m.fkgl_original, m.fkgl_simplified, m.fkgl_reduction,
      m.gfi_original, m.gfi_simplified, m.gfi_reduction,
      m.smog_original, m.smog_simplified, m.smog_reduction,
      m.cli_original, m.cli_simplified, m.cli_reduction,
      m.asl_original, m.asl_simplified,
      m.asw_original, m.asw_simplified,
      m.ttr_original, m.ttr_simplified,
      m.semantic_similarity,
      m.compression_ratio, m.jargon_count_original, m.jargon_count_simplified, m.jargon_reduction_pct,
      m.entities_preserved, m.entity_recall, m.numeric_accuracy_pct,
      m.risk_precision, m.risk_recall, m.risk_f1,
      m.processing_time_ms, m.estimated_tokens_original, m.estimated_tokens_simplified,
    ].join(',');
  }).join('\n');

  const content = [
    'DOCUMENT-LEVEL METRICS', docRows, '',
    'PER-CLAUSE METRICS', clauseHeader, clauseRows,
  ].join('\n');

  const blob = new Blob([content], { type: 'text/csv' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `plainsense_metrics_${Date.now()}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

// ═══════════════════════════════════════════════════════════════════════════
//  Main export
// ═══════════════════════════════════════════════════════════════════════════

export default function MetricsPanel({ documentMetrics: m, clauses }) {
  if (!m) {
    return (
      <div className="text-center py-16 text-gray-400">
        <BarChart2 className="w-10 h-10 mx-auto mb-3 opacity-40" />
        <p className="text-sm">Metrics will appear after processing.</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-gray-900 flex items-center gap-2">
            <BarChart2 className="w-5 h-5 text-gray-500" />
            Evaluation Report
          </h2>
          <p className="text-xs text-gray-500 mt-0.5">
            4-module research framework · {m.total_clauses} clause{m.total_clauses !== 1 ? 's' : ''}
          </p>
        </div>
        <button
          onClick={() => exportCSV(m, clauses || [])}
          className="flex items-center gap-1.5 text-xs text-gray-600 hover:text-gray-900 border border-gray-200 hover:border-gray-400 rounded-lg px-3 py-1.5 transition-colors"
        >
          <Download className="w-3.5 h-3.5" />
          Export CSV
        </button>
      </div>

      {/* 4 research modules */}
      <Module1 m={m} />
      <Module2 m={m} />
      <Module3 m={m} />
      <Module4 m={m} />

      {/* Per-clause table */}
      <ClauseBreakdown clauses={clauses} />
    </div>
  );
}
