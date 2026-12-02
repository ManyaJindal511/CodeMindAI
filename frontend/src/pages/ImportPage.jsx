import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { 
  UploadCloud, 
  FileCheck2, 
  AlertCircle, 
  Loader2, 
  ArrowRight,
  FolderArchive,
  CheckCircle2,
  Code2,
  FileText,
  FolderGit2
} from 'lucide-react';
import { uploadRepositoryZip, importGitHubRepository } from '../services/api';

const GithubIcon = ({ className = "w-4 h-4" }) => (
  <svg className={className} fill="currentColor" viewBox="0 0 24 24">
    <path fillRule="evenodd" clipRule="evenodd" d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z" />
  </svg>
);

export default function ImportPage() {
  const [activeTab, setActiveTab] = useState('zip'); // 'zip' or 'github'

  // ZIP Form State
  const [selectedFile, setSelectedFile] = useState(null);
  
  // GitHub Form State
  const [githubUrl, setGithubUrl] = useState('');

  // Processing State
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState(null);
  const [ingestedResult, setIngestedResult] = useState(null);

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      if (!file.name.toLowerCase().endsWith('.zip')) {
        setError('Please select a valid .zip file');
        setSelectedFile(null);
        return;
      }
      setError(null);
      setSelectedFile(file);
    }
  };

  const handleZipSubmit = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setError('Please select a ZIP file to upload');
      return;
    }

    setIsProcessing(true);
    setError(null);
    setIngestedResult(null);

    try {
      const data = await uploadRepositoryZip(selectedFile);
      setIngestedResult(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to process ZIP upload. Please try again.');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleGitHubSubmit = async (e) => {
    e.preventDefault();
    if (!githubUrl.trim()) {
      setError('Please enter a public GitHub repository URL');
      return;
    }

    setIsProcessing(true);
    setError(null);
    setIngestedResult(null);

    try {
      const data = await importGitHubRepository(githubUrl.trim());
      setIngestedResult(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to import GitHub repository. Ensure the repository is public.');
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-12">
      <div className="text-center mb-10">
        <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">
          Import & Ingest Codebase
        </h1>
        <p className="mt-2 text-slate-600 dark:text-slate-400 text-sm max-w-lg mx-auto">
          Upload a ZIP archive of your source code or import any public GitHub repository to begin analysis.
        </p>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-slate-200 dark:border-slate-800 mb-8 max-w-md mx-auto">
        <button
          onClick={() => { setActiveTab('zip'); setError(null); setIngestedResult(null); }}
          className={`flex-1 py-3 text-sm font-semibold text-center border-b-2 transition-colors flex items-center justify-center space-x-2 ${
            activeTab === 'zip'
              ? 'border-indigo-600 text-indigo-600 dark:text-indigo-400'
              : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400'
          }`}
        >
          <FolderArchive className="w-4 h-4" />
          <span>ZIP Upload</span>
        </button>

        <button
          onClick={() => { setActiveTab('github'); setError(null); setIngestedResult(null); }}
          className={`flex-1 py-3 text-sm font-semibold text-center border-b-2 transition-colors flex items-center justify-center space-x-2 ${
            activeTab === 'github'
              ? 'border-indigo-600 text-indigo-600 dark:text-indigo-400'
              : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400'
          }`}
        >
          <GithubIcon className="w-4 h-4" />
          <span>Public GitHub URL</span>
        </button>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="mb-6 p-4 rounded-xl bg-red-50 dark:bg-red-950/50 border border-red-200 dark:border-red-800/60 text-red-700 dark:text-red-300 text-sm flex items-start space-x-3">
          <AlertCircle className="w-5 h-5 text-red-500 shrink-0 mt-0.5" />
          <div>
            <span className="font-semibold block mb-1">Import Failed</span>
            <span>{error}</span>
          </div>
        </div>
      )}

      {/* Forms Section */}
      {!ingestedResult && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-8 shadow-sm">
          {activeTab === 'zip' ? (
            <form onSubmit={handleZipSubmit} className="space-y-6">
              <div className="border-2 border-dashed border-slate-300 dark:border-slate-700 rounded-xl p-8 text-center hover:border-indigo-500 transition-colors bg-slate-50/50 dark:bg-slate-800/30">
                <input
                  type="file"
                  id="zip-upload"
                  accept=".zip"
                  onChange={handleFileChange}
                  className="hidden"
                />
                <label htmlFor="zip-upload" className="cursor-pointer flex flex-col items-center">
                  <div className="w-14 h-14 rounded-2xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-500 flex items-center justify-center mb-4">
                    <UploadCloud className="w-7 h-7" />
                  </div>
                  <span className="font-semibold text-slate-800 dark:text-slate-200 text-base">
                    {selectedFile ? selectedFile.name : 'Click to upload or drag & drop ZIP file'}
                  </span>
                  <span className="text-xs text-slate-400 mt-1">
                    Supports .zip archives containing project source code (Max 100MB)
                  </span>
                </label>
              </div>

              <button
                type="submit"
                disabled={!selectedFile || isProcessing}
                className="w-full py-3 px-6 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-semibold shadow-md shadow-indigo-500/20 transition-all flex items-center justify-center space-x-2"
              >
                {isProcessing ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    <span>Extracting & Processing Repository...</span>
                  </>
                ) : (
                  <span>Submit ZIP for Ingestion</span>
                )}
              </button>
            </form>
          ) : (
            <form onSubmit={handleGitHubSubmit} className="space-y-6">
              <div>
                <label className="block text-sm font-semibold text-slate-700 dark:text-slate-300 mb-2">
                  Public GitHub Repository URL
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
                    <GithubIcon className="w-5 h-5" />
                  </div>
                  <input
                    type="url"
                    value={githubUrl}
                    onChange={(e) => setGithubUrl(e.target.value)}
                    placeholder="https://github.com/owner/repository"
                    className="w-full pl-11 pr-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 text-sm"
                  />
                </div>
                <p className="text-xs text-slate-400 mt-2">
                  Repository must be public. Private repositories are not supported.
                </p>
              </div>

              <button
                type="submit"
                disabled={!githubUrl.trim() || isProcessing}
                className="w-full py-3 px-6 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-semibold shadow-md shadow-indigo-500/20 transition-all flex items-center justify-center space-x-2"
              >
                {isProcessing ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    <span>Cloning & Parsing GitHub Repo...</span>
                  </>
                ) : (
                  <span>Import GitHub Repository</span>
                )}
              </button>
            </form>
          )}
        </div>
      )}

      {/* Post-submission Ingestion Summary Card */}
      {ingestedResult && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-8 shadow-lg space-y-6 animate-fade-in">
          <div className="flex items-center space-x-3 text-emerald-600 dark:text-emerald-400">
            <CheckCircle2 className="w-8 h-8" />
            <div>
              <h2 className="text-xl font-bold text-slate-900 dark:text-white">
                Ingestion Completed Successfully!
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Repository ready for interactive tree navigation.
              </p>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700/60 grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <span className="text-xs text-slate-400 font-medium block">Repository Name</span>
              <span className="text-sm font-bold text-slate-800 dark:text-slate-200 truncate block">
                {ingestedResult.name}
              </span>
            </div>

            <div>
              <span className="text-xs text-slate-400 font-medium block">Status</span>
              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300">
                {ingestedResult.status}
              </span>
            </div>

            <div>
              <span className="text-xs text-slate-400 font-medium block">Total File Count</span>
              <span className="text-sm font-bold text-slate-800 dark:text-slate-200">
                {ingestedResult.total_files} files ({ingestedResult.source_files} source)
              </span>
            </div>

            <div>
              <span className="text-xs text-slate-400 font-medium block">Total Line Count</span>
              <span className="text-sm font-bold text-slate-800 dark:text-slate-200">
                {ingestedResult.total_lines} lines
              </span>
            </div>
          </div>

          {/* Languages Breakdown */}
          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3">
              Detected Programming Languages
            </h4>
            <div className="flex flex-wrap gap-2">
              {ingestedResult.languages && Object.entries(ingestedResult.languages).map(([lang, count]) => (
                <span
                  key={lang}
                  className="px-3 py-1 rounded-lg text-xs font-medium bg-indigo-50 dark:bg-indigo-950/80 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800/50"
                >
                  {lang}: {count} {count === 1 ? 'file' : 'files'}
                </span>
              ))}
            </div>
          </div>

          <div className="pt-4 flex justify-end space-x-4 border-t border-slate-100 dark:border-slate-800">
            <button
              onClick={() => { setIngestedResult(null); setSelectedFile(null); setGithubUrl(''); }}
              className="px-4 py-2 rounded-xl text-sm font-semibold text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            >
              Import Another Repository
            </button>
            <Link
              to={`/repositories/${ingestedResult.id}`}
              className="px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-sm shadow-md shadow-indigo-500/20 transition-all flex items-center space-x-2"
            >
              <span>Open Repository Dashboard</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}
