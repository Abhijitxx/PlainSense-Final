/**
 * Download data as JSON file
 * @param {Object} data - Data to download
 * @param {string} filename - File name
 */
export function downloadJSON(data, filename = 'legal-analysis-results.json') {
  const blob = new Blob([JSON.stringify(data, null, 2)], {
    type: 'application/json',
  });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

/**
 * Truncate text to specified length
 * @param {string} text
 * @param {number} maxLength
 * @returns {string}
 */
export function truncateText(text, maxLength = 200) {
  if (!text || text.length <= maxLength) return text;
  return text.substring(0, maxLength) + '...';
}

/**
 * Count words in text
 * @param {string} text
 * @returns {number}
 */
export function wordCount(text) {
  if (!text) return 0;
  return text.trim().split(/\s+/).filter(Boolean).length;
}

/**
 * Format date for display
 * @param {Date} date
 * @returns {string}
 */
export function formatDate(date = new Date()) {
  return new Intl.DateTimeFormat('en-IN', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

/**
 * Get risk severity color classes
 * @param {string} riskText
 * @returns {string}
 */
export function getRiskSeverityClass(riskText) {
  const lower = riskText.toLowerCase();
  if (lower.includes('[high]') || lower.includes('high alert') || lower.includes('high')) {
    return 'border-red-200 bg-red-50 text-red-800';
  }
  if (lower.includes('caution') || lower.includes('medium')) {
    return 'border-yellow-200 bg-yellow-50 text-yellow-800';
  }
  return 'border-blue-100 bg-blue-50 text-blue-800';
}

/**
 * Get risk emoji
 * @param {string} riskText
 * @returns {string}
 */
export function getRiskIcon(riskText) {
  const lower = riskText.toLowerCase();
  if (lower.includes('high') || lower.includes('alert')) return '🚨';
  if (lower.includes('caution') || lower.includes('medium')) return '⚡';
  if (lower.includes('financial') || lower.includes('💰')) return '💰';
  if (lower.includes('privacy') || lower.includes('🔐')) return '🔐';
  return '📋';
}
