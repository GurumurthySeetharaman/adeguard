import React, { useState, useRef } from 'react';
import { Search, AlertCircle, CheckCircle, Lightbulb, Loader2, Copy, Check } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { SeverityBadge } from '../components/ui/SeverityBadge';
import { Loader } from '../components/ui/Loader';
import { analyzeText } from '../api/client';
import type { AnalyzeResponse, Entity } from '../types';
import axios from 'axios';
import { useClipboard } from '../hooks/useClipboard';
import { useKeyboardShortcut } from '../hooks/useKeyboardShortcut';
import { useToast } from '../context/ToastContext';

// Explainability types
interface FeatureImportance {
  feature: string;
  importance: number;
  direction: string;
}

interface ExplainResponse {
  text: string;
  prediction: string;
  confidence: number;
  features: FeatureImportance[];
  processing_time_ms: number;
  error?: string;
}

// Component to highlight entities in text
const HighlightedText = ({ text, entities }: { text: string; entities: Entity[] }) => {
  if (!entities.length) {
    return <span>{text}</span>;
  }

  const sortedEntities = [...entities].sort((a, b) => a.start - b.start);
  
  const parts: React.ReactNode[] = [];
  let lastEnd = 0;

  sortedEntities.forEach((entity, index) => {
    if (entity.start > lastEnd) {
      parts.push(<span key={`text-${index}`}>{text.slice(lastEnd, entity.start)}</span>);
    }

    const colorClass = entity.label === 'ADE' 
      ? 'bg-red-100 dark:bg-red-900/50 text-red-800 dark:text-red-200 border-red-300 dark:border-red-700' 
      : 'bg-blue-100 dark:bg-blue-900/50 text-blue-800 dark:text-blue-200 border-blue-300 dark:border-blue-700';
    
    parts.push(
      <span
        key={`entity-${index}`}
        className={`px-1 py-0.5 rounded border ${colorClass} font-medium`}
        title={`${entity.label} (${(entity.confidence * 100).toFixed(0)}% confidence)`}
      >
        {entity.text}
      </span>
    );

    lastEnd = entity.end;
  });

  if (lastEnd < text.length) {
    parts.push(<span key="text-end">{text.slice(lastEnd)}</span>);
  }

  return <>{parts}</>;
};

// Feature importance bar component
const FeatureBar = ({ feature, importance, direction, maxImportance }: {
  feature: string;
  importance: number;
  direction: string;
  maxImportance: number;
}) => {
  const widthPercent = (importance / maxImportance) * 100;
  const isPositive = direction === 'positive';
  
  return (
    <div className="flex items-center gap-3 py-1">
      <div className="w-24 text-sm font-medium text-gray-700 dark:text-gray-300 truncate" title={feature}>
        {feature}
      </div>
      <div className="flex-1 h-5 bg-gray-100 dark:bg-gray-700 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all ${
            isPositive ? 'bg-green-500' : 'bg-red-400'
          }`}
          style={{ width: `${widthPercent}%` }}
        />
      </div>
      <div className="w-16 text-xs text-gray-500 dark:text-gray-400 text-right">
        {isPositive ? '+' : '-'}{importance.toFixed(3)}
      </div>
    </div>
  );
};

export const Analyze = () => {
  const [inputText, setInputText] = useState('');
  const [patientAge, setPatientAge] = useState<string>('');
  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  // Explainability state
  const [explanation, setExplanation] = useState<ExplainResponse | null>(null);
  const [loadingExplanation, setLoadingExplanation] = useState(false);
  const [showExplanation, setShowExplanation] = useState(false);

  // Refs for auto-scroll
  const resultsRef = useRef<HTMLDivElement>(null);
  const explanationRef = useRef<HTMLDivElement>(null);

  // Hooks
  const { copy, copied } = useClipboard();
  const { success, error: showError } = useToast();

  const handleAnalyze = async () => {
    if (!inputText.trim()) {
      showError('Input Required', 'Please enter text to analyze');
      return;
    }

    setLoading(true);
    setError(null);
    setExplanation(null);
    setShowExplanation(false);

    try {
      const response = await analyzeText({
        text: inputText,
        patient_age: patientAge ? parseFloat(patientAge) : null,
      });
      setResult(response);
      success('Analysis Complete', `Found ${response.entities.length} entities • Severity: ${response.severity}`);
      
      // Auto-scroll to results
      setTimeout(() => {
        resultsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 100);
      
    } catch (err) {
      setError('Analysis failed. Please check if the API is running.');
      showError('Analysis Failed', 'Please check if the API is running');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleExplain = async () => {
    if (!inputText.trim()) return;
    
    setLoadingExplanation(true);
    setShowExplanation(true);
    
    try {
      const response = await axios.post<ExplainResponse>(
        'http://localhost:8000/api/explain',
        { text: inputText, num_features: 10 }
      );
      setExplanation(response.data);
      success('Explanation Ready', 'LIME analysis completed');
      
      // Auto-scroll to explanation
      setTimeout(() => {
        explanationRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 100);
      
    } catch (err) {
      console.error('Explanation failed:', err);
      showError('Explanation Failed', 'Could not generate LIME explanation');
      setExplanation(null);
    } finally {
      setLoadingExplanation(false);
    }
  };

  const handleClear = () => {
    setInputText('');
    setPatientAge('');
    setResult(null);
    setError(null);
    setExplanation(null);
    setShowExplanation(false);
  };

  const handleCopyResults = () => {
    if (!result) return;
    
    const resultText = `
ADEGuard Analysis Results
=========================
Severity: ${result.severity} (${(result.severity_confidence * 100).toFixed(0)}% confidence)
Age Group: ${result.age_group}
Entities Found: ${result.entities.length}
ADEs: ${result.entities.filter(e => e.label === 'ADE').map(e => e.text).join(', ')}
Drugs: ${result.entities.filter(e => e.label === 'DRUG').map(e => e.text).join(', ')}
Summary: ${result.summary}
    `.trim();
    
    copy(resultText);
    success('Copied!', 'Results copied to clipboard');
  };

  // Keyboard shortcut: Ctrl+Enter to analyze
  useKeyboardShortcut({
    key: 'Enter',
    modifiers: ['ctrl'],
    callback: handleAnalyze,
    enabled: !loading && inputText.trim().length > 0,
  });

  const exampleTexts = [
    "Patient experienced severe headache and mild nausea after receiving Pfizer COVID-19 vaccine. Also reported injection site pain and fatigue.",
    "45-year-old female developed chest pain and shortness of breath following Moderna vaccination. Required hospitalization.",
    "Child reported mild fever and arm soreness after flu shot. Symptoms resolved within 24 hours.",
  ];

  const maxImportance = explanation?.features?.length 
    ? Math.max(...explanation.features.map(f => f.importance))
    : 1;

  return (
    <div className="space-y-6">
      {/* Page title */}
      <div>
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Analyze Text</h2>
        <p className="text-gray-500 dark:text-gray-400 mt-1">
          Enter symptom description to detect adverse drug events
          <span className="text-xs ml-2 text-gray-400">(Ctrl+Enter to analyze)</span>
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Input Section */}
        <Card>
          <CardHeader>
            <CardTitle>Input</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Text input */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Symptom Description
              </label>
              <textarea
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                placeholder="Enter free-text symptom description..."
                className="w-full h-40 px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 resize-none bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-400"
              />
            </div>

            {/* Age input */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Patient Age (optional)
              </label>
              <input
                type="number"
                value={patientAge}
                onChange={(e) => setPatientAge(e.target.value)}
                placeholder="Enter age in years"
                className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-400"
                min="0"
                max="120"
              />
            </div>

            {/* Buttons */}
            <div className="flex gap-3">
              <Button onClick={handleAnalyze} disabled={loading}>
                {loading ? (
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <Search className="h-4 w-4 mr-2" />
                )}
                {loading ? 'Analyzing...' : 'Analyze'}
              </Button>
              <Button variant="outline" onClick={handleClear}>
                Clear
              </Button>
            </div>

            {/* Error message */}
            {error && (
              <div className="flex items-center gap-2 text-red-600 dark:text-red-400 text-sm">
                <AlertCircle className="h-4 w-4" />
                {error}
              </div>
            )}

            {/* Example texts */}
            <div>
              <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Quick Examples:</p>
              <div className="space-y-2">
                {exampleTexts.map((text, index) => (
                  <button
                    key={index}
                    onClick={() => setInputText(text)}
                    className="w-full text-left text-sm text-gray-600 dark:text-gray-400 hover:text-blue-600 dark:hover:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-900/20 p-2 rounded border border-gray-200 dark:border-gray-700 truncate transition-colors"
                  >
                    {text.slice(0, 80)}...
                  </button>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Results Section */}
        <div ref={resultsRef}>
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>Results</CardTitle>
                {result && (
                  <button
                    onClick={handleCopyResults}
                    className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
                    title="Copy results"
                  >
                    {copied ? (
                      <Check className="h-4 w-4 text-green-500" />
                    ) : (
                      <Copy className="h-4 w-4 text-gray-500" />
                    )}
                  </button>
                )}
              </div>
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="flex items-center justify-center h-64">
                  <Loader text="Analyzing text..." />
                </div>
              ) : result ? (
                <div className="space-y-6">
                  {/* Severity */}
                  <div>
                    <p className="text-sm font-medium text-gray-500 dark:text-gray-400 mb-2">Severity Classification</p>
                    <div className="flex items-center gap-3">
                      <SeverityBadge severity={result.severity} size="lg" />
                      <span className="text-sm text-gray-500 dark:text-gray-400">
                        {(result.severity_confidence * 100).toFixed(0)}% confidence
                      </span>
                    </div>
                  </div>

                  {/* Age Group */}
                  <div>
                    <p className="text-sm font-medium text-gray-500 dark:text-gray-400 mb-2">Patient Age Group</p>
                    <span className="inline-flex items-center px-3 py-1 rounded-full bg-gray-100 dark:bg-gray-700 text-gray-800 dark:text-gray-200 text-sm font-medium">
                      {result.age_group.charAt(0).toUpperCase() + result.age_group.slice(1)}
                    </span>
                  </div>

                  {/* Highlighted Text */}
                  <div>
                    <p className="text-sm font-medium text-gray-500 dark:text-gray-400 mb-2">Detected Entities</p>
                    <div className="p-4 bg-gray-50 dark:bg-gray-800 rounded-lg text-sm leading-relaxed text-gray-900 dark:text-gray-100">
                      <HighlightedText text={result.original_text} entities={result.entities} />
                    </div>
                    <div className="flex gap-4 mt-2 text-xs text-gray-500 dark:text-gray-400">
                      <span className="flex items-center gap-1">
                        <span className="w-3 h-3 bg-red-100 dark:bg-red-900 border border-red-300 dark:border-red-700 rounded"></span>
                        ADE
                      </span>
                      <span className="flex items-center gap-1">
                        <span className="w-3 h-3 bg-blue-100 dark:bg-blue-900 border border-blue-300 dark:border-blue-700 rounded"></span>
                        Drug
                      </span>
                    </div>
                  </div>

                  {/* Entity List */}
                  <div>
                    <p className="text-sm font-medium text-gray-500 dark:text-gray-400 mb-2">
                      Entities Found ({result.entities.length})
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {result.entities.map((entity, index) => (
                        <span
                          key={index}
                          className={`px-2 py-1 text-xs rounded-full ${
                            entity.label === 'ADE'
                              ? 'bg-red-100 dark:bg-red-900/50 text-red-700 dark:text-red-300'
                              : 'bg-blue-100 dark:bg-blue-900/50 text-blue-700 dark:text-blue-300'
                          }`}
                        >
                          {entity.text} ({entity.label})
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Summary */}
                  <div>
                    <p className="text-sm font-medium text-gray-500 dark:text-gray-400 mb-2">Summary</p>
                    <p className="text-sm text-gray-700 dark:text-gray-300 bg-green-50 dark:bg-green-900/20 p-3 rounded-lg border border-green-200 dark:border-green-800">
                      <CheckCircle className="h-4 w-4 text-green-600 dark:text-green-400 inline mr-2" />
                      {result.summary}
                    </p>
                  </div>

                  {/* Explain Button */}
                  <div className="pt-2 border-t border-gray-100 dark:border-gray-700">
                    <Button 
                      variant="outline" 
                      onClick={handleExplain}
                      disabled={loadingExplanation}
                      className="w-full"
                    >
                      {loadingExplanation ? (
                        <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                      ) : (
                        <Lightbulb className="h-4 w-4 mr-2" />
                      )}
                      {loadingExplanation ? 'Generating Explanation...' : 'Explain Why'}
                    </Button>
                  </div>

                  {/* Processing time */}
                  <p className="text-xs text-gray-400">
                    Processed in {result.processing_time_ms.toFixed(0)}ms
                  </p>
                </div>
              ) : (
                <div className="flex flex-col items-center justify-center h-64 text-gray-400">
                  <Search className="h-12 w-12 mb-4" />
                  <p>Enter text and click Analyze to see results</p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Explainability Section */}
      {showExplanation && (
        <div ref={explanationRef}>
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Lightbulb className="h-5 w-5 text-amber-500" />
                Severity Explanation (LIME)
              </CardTitle>
            </CardHeader>
            <CardContent>
              {loadingExplanation ? (
                <div className="flex items-center justify-center h-32">
                  <Loader text="Generating LIME explanation..." />
                </div>
              ) : explanation ? (
                <div className="space-y-4">
                  {/* Prediction summary */}
                  <div className="flex items-center gap-4 p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
                    <div>
                      <p className="text-sm text-gray-500 dark:text-gray-400">Prediction</p>
                      <p className="text-lg font-bold text-gray-900 dark:text-white capitalize">{explanation.prediction}</p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-500 dark:text-gray-400">Confidence</p>
                      <p className="text-lg font-bold text-gray-900 dark:text-white">{(explanation.confidence * 100).toFixed(0)}%</p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-500 dark:text-gray-400">Processing Time</p>
                      <p className="text-lg font-bold text-gray-900 dark:text-white">{explanation.processing_time_ms?.toFixed(0)}ms</p>
                    </div>
                  </div>

                  {/* Feature importance */}
                  <div>
                    <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-3">
                      Feature Importance (words contributing to prediction)
                    </p>
                    <div className="space-y-1">
                      {explanation.features.map((feature, index) => (
                        <FeatureBar
                          key={index}
                          feature={feature.feature}
                          importance={feature.importance}
                          direction={feature.direction}
                          maxImportance={maxImportance}
                        />
                      ))}
                    </div>
                    <div className="flex gap-4 mt-4 text-xs text-gray-500 dark:text-gray-400">
                      <span className="flex items-center gap-1">
                        <span className="w-3 h-3 bg-green-500 rounded"></span>
                        Positive (increases severity)
                      </span>
                      <span className="flex items-center gap-1">
                        <span className="w-3 h-3 bg-red-400 rounded"></span>
                        Negative (decreases severity)
                      </span>
                    </div>
                  </div>

                  {/* Explanation note */}
                  <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg text-sm text-blue-700 dark:text-blue-300">
                    <strong>How to read:</strong> LIME identifies which words most influenced the severity 
                    classification. Green bars show words that pushed the prediction toward the classified 
                    severity, while red bars show words that suggested a different severity level.
                  </div>
                </div>
              ) : (
                <div className="text-center text-gray-500 dark:text-gray-400 py-8">
                  Failed to generate explanation. Please try again.
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
};