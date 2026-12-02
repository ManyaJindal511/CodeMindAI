import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { 
  Search, 
  Sparkles, 
  ArrowLeft, 
  FileCode2, 
  Hash, 
  Code2, 
  Loader2, 
  AlertCircle,
  HelpCircle,
  ExternalLink,
  Zap
} from 'lucide-react';
import { searchRepositoryCode, fetchRepositoryById } from '../services/api';

export default function SearchPage() {
  const { id } = useParams();

  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [isSearching, setIsSearching] = useState(false);
  const [repoName, setRepoName] = useState('');
  const [error, setError] = useState(null);
  const [hasSearched, setHasSearched] = useState(false);

  useEffect(() => {
    if (id) {
      fetchRepositoryById(id)
        .then(data => setRepoName(data.name))
        .catch(() => setRepoName('Repository'));
    }
  }, [id]);

  const sampleQueries = [
    "What does the authentication module do?",
    "Where is database connection configured?",
    "Where is UserController?",
    "How are file uploads handled?",
    "FastAPI router endpoints"
  ];

  const handleSearch = async (e, searchQuery = null) => {
    if (e) e.preventDefault();
    const q = searchQuery || query;
    if (!q.trim()) return;

    setIsSearching(true);
    setError(null);
    setHasSearched(true);

    try {
      const data = await searchRepositoryCode(id, q.trim(), 8);
      setResults(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to perform semantic code search.');
    } finally {
      setIsSearching(false);
    }
  };

  const handleSampleClick = (sample) => {
    setQuery(sample);
    handleSearch(null, sample);
  };

  const getScoreBadge = (score) => {
    const pct = Math.round(score * 100);
    let colorClass = 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300';
    if (pct >= 75) colorClass = 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300';
    else if (pct >= 50) colorClass = 'bg-indigo-100 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300';
    else if (pct >= 30) colorClass = 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300';

    return (
      <span className={`px-2.5 py-1 rounded-full text-xs font-mono font-bold ${colorClass}`}>
        {pct}% match
      </span>
    );
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      
      {/* Navigation & Header */}
      <div className="flex items-center justify-between">
        <Link
          to={`/repositories/${id}`}
          className="inline-flex items-center space-x-2 text-sm font-semibold text-slate-600 dark:text-slate-400 hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to {repoName || 'Dashboard'}</span>
        </Link>

        <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-indigo-50 dark:bg-indigo-950/80 border border-indigo-200 dark:border-indigo-800/60 text-indigo-700 dark:text-indigo-300 text-xs font-semibold">
          <Sparkles className="w-3.5 h-3.5 text-indigo-500" />
          <span>FAISS Vector Search Engine</span>
        </div>
      </div>

      <div className="text-center max-w-2xl mx-auto space-y-3">
        <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">
          Semantic Code Search
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Query codebase structure, concepts, and logic in natural language. Powered by Hugging Face SentenceTransformer & FAISS vector embeddings.
        </p>
      </div>

      {/* Search Input Bar */}
      <form onSubmit={(e) => handleSearch(e)} className="max-w-3xl mx-auto">
        <div className="relative flex items-center shadow-lg rounded-2xl overflow-hidden border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900">
          <div className="pl-4 text-slate-400">
            <Search className="w-5 h-5" />
          </div>
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search code semantics (e.g. 'How does authentication work?', 'UserController')..."
            className="w-full py-4 px-4 bg-transparent text-slate-900 dark:text-white placeholder-slate-400 text-sm focus:outline-none"
          />
          <button
            type="submit"
            disabled={isSearching || !query.trim()}
            className="m-2 px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-semibold text-sm shadow-md transition-all flex items-center space-x-2 shrink-0"
          >
            {isSearching ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Searching...</span>
              </>
            ) : (
              <>
                <Zap className="w-4 h-4" />
                <span>Search</span>
              </>
            )}
          </button>
        </div>
      </form>

      {/* Sample Query Suggestion Chips */}
      <div className="max-w-3xl mx-auto">
        <div className="flex items-center space-x-2 mb-2 text-xs font-semibold text-slate-400 uppercase tracking-wider">
          <HelpCircle className="w-3.5 h-3.5" />
          <span>Try example queries:</span>
        </div>
        <div className="flex flex-wrap gap-2">
          {sampleQueries.map((sample) => (
            <button
              key={sample}
              onClick={() => handleSampleClick(sample)}
              className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-indigo-50 dark:hover:bg-indigo-950/60 hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors border border-slate-200 dark:border-slate-700/60"
            >
              {sample}
            </button>
          ))}
        </div>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="max-w-3xl mx-auto p-4 rounded-xl bg-red-50 dark:bg-red-950/50 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-sm flex items-center space-x-3">
          <AlertCircle className="w-5 h-5 text-red-500 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Search Results List */}
      <div className="max-w-4xl mx-auto space-y-4">
        {hasSearched && !isSearching && results.length === 0 && (
          <div className="p-12 text-center bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl">
            <p className="text-sm font-semibold text-slate-700 dark:text-slate-300">No matching code chunks found</p>
            <p className="text-xs text-slate-400 mt-1">Try phrasing your query differently or index the repository.</p>
          </div>
        )}

        {results.map((res, idx) => (
          <div
            key={res.chunk_id || idx}
            className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-3 hover:border-indigo-500/60 transition-colors"
          >
            {/* Header info */}
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div className="flex items-center space-x-2">
                <FileCode2 className="w-4 h-4 text-indigo-500 shrink-0" />
                <span className="font-mono text-sm font-bold text-slate-900 dark:text-white">
                  {res.file_path}
                </span>
                <span className="px-2 py-0.5 rounded text-xs font-semibold bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                  {res.language}
                </span>
              </div>

              <div className="flex items-center space-x-3">
                {getScoreBadge(res.similarity_score)}
                <span className="text-xs font-mono text-slate-400">
                  Lines {res.start_line} - {res.end_line}
                </span>
              </div>
            </div>

            {/* Sub-header class / function metadata badges */}
            {(res.class_name || res.function_name) && (
              <div className="flex flex-wrap gap-2 text-xs font-mono">
                {res.class_name && (
                  <span className="px-2 py-0.5 rounded bg-purple-50 dark:bg-purple-950 text-purple-700 dark:text-purple-300 border border-purple-200 dark:border-purple-800/50">
                    class {res.class_name}
                  </span>
                )}
                {res.function_name && (
                  <span className="px-2 py-0.5 rounded bg-blue-50 dark:bg-blue-950 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800/50">
                    fn {res.function_name}()
                  </span>
                )}
              </div>
            )}

            {/* Code Snippet Box */}
            <div className="p-4 rounded-xl bg-slate-900 text-slate-100 font-mono text-xs overflow-x-auto max-h-64 leading-relaxed">
              <pre>{res.code_snippet}</pre>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
