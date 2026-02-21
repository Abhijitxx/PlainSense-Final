import axios from 'axios';

const API_BASE_URL = '/api';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 180000, // 3 minutes for large documents
});

// Request interceptor for logging
apiClient.interceptors.request.use(
  (config) => {
    console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`);
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor for error handling
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      'An unexpected error occurred';
    console.error('[API Error]', message);
    return Promise.reject({ ...error, message });
  }
);

/**
 * Upload a document file and extract text using OCR
 * @param {File} file - PDF or image file
 * @returns {Promise<{extracted_text: string, extraction_method: string, filename: string}>}
 */
export async function uploadDocument(file) {
  const formData = new FormData();
  formData.append('file', file);

  const response = await apiClient.post('/document/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

  return response.data;
}

/**
 * Process document text for simplification and risk analysis
 * @param {string} documentText - The extracted or input text
 * @param {string} language - Target language code ('en', 'ta', 'hi')
 * @returns {Promise<{clauses: Array, document_risk_summary: Array}>}
 */
export async function processDocument(documentText, language = 'en') {
  const response = await apiClient.post('/simplify/process', {
    document_text: documentText,
    target_language: language,
  });

  return response.data;
}

/**
 * Process raw text input directly
 * @param {string} text
 * @param {string} language
 * @returns {Promise}
 */
export async function processTextInput(text, language = 'en') {
  const response = await apiClient.post('/simplify/text-input', {
    text,
    target_language: language,
  });
  return response.data;
}

/**
 * Get supported languages
 * @returns {Promise<{languages: Array}>}
 */
export async function getSupportedLanguages() {
  const response = await apiClient.get('/simplify/languages');
  return response.data;
}

/**
 * Translate already-simplified clauses on-demand (batched, single Gemini call)
 * @param {string[]} simplifiedClauses - Array of simplified clause texts
 * @param {string} language - Target language code ('hi', 'ta', 'mr', 'te', 'kn')
 * @returns {Promise<{translations: string[]}>}
 */
export async function translateClauses(simplifiedClauses, language) {
  const response = await apiClient.post('/simplify/translate', {
    simplified_clauses: simplifiedClauses,
    target_language: language,
  });
  return response.data; // { translations: [...] }
}

/**
 * Health check
 * @returns {Promise<{status: string}>}
 */
export async function healthCheck() {
  const response = await apiClient.get('/health');
  return response.data;
}
