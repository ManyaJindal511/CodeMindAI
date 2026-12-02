import React, { useEffect, useMemo, useState } from 'react';
import { useParams, Link, useNavigate, useSearchParams } from 'react-router-dom';
import { 
  FolderGit2, 
  Files, 
  Code2, 
  Hash, 
  Trash2, 
  ArrowLeft, 
  Globe, 
  Archive,
  RefreshCw,
  AlertCircle,
  Boxes,
  ListFilter,
  Import as ImportIcon,
  Search,
  Sparkles,
  CheckCircle2,
  Loader2
} from 'lucide-react';
import { 
  fetchRepositoryById, 
  fetchFileContent, 
  deleteRepository,
  fetchRepositoryIndexStatus,
  fetchRepositoryDashboard,
  chatWithRepository,
} from '../services/api';
import FileTree from '../components/FileTree';
import FileViewer from '../components/FileViewer';
import LanguageDistribution from '../components/LanguageDistribution';

export default function DashboardPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [repoData, setRepoData] = useState(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [fileContentData, setFileContentData] = useState(null);
  const [indexStatus, setIndexStatus] = useState(null);
  const [loadingRepo, setLoadingRepo] = useState(true);
  const [loadingFile, setLoadingFile] = useState(false);
  const [error, setError] = useState(null);
  const [dashboard, setDashboard] = useState(null);
  const [activeTab, setActiveTab] = useState('overview');
  const [fileQuery, setFileQuery] = useState('');
  const [languageFilter, setLanguageFilter] = useState('all');
  const [actionResult, setActionResult] = useState(null);
  const [actionLoading, setActionLoading] = useState(false);

  const loadRepository = async () => {
    try {
      setLoadingRepo(true);
      setError(null);
      const data = await fetchRepositoryById(id);
      setRepoData(data);
      fetchRepositoryDashboard(id).then(setDashboard).catch((err) => console.error('Failed to load intelligence:', err));
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load repository details');
    } finally {
      setLoadingRepo(false);
    }
  };

  const filteredTree = useMemo(() => {
    const filterNodes = (nodes) => (nodes || []).map((node) => {
      if (node.type === 'directory') {
        const children = filterNodes(node.children);
        return children.length ? { ...node, children } : null;
      }
      const matchesQuery = !fileQuery || node.path.toLowerCase().includes(fileQuery.toLowerCase());
      const matchesLanguage = languageFilter === 'all' || node.language === languageFilter;
      return matchesQuery && matchesLanguage ? node : null;
    }).filter(Boolean);
    return filterNodes(repoData?.tree);
  }, [repoData, fileQuery, languageFilter]);

  const runQuickAction = async (question) => {
    setActionLoading(true);
    setActionResult(null);
    try {
      const response = await chatWithRepository(id, question);
      setActionResult(response.answer);
    } catch (err) {
      setActionResult(err.response?.data?.detail || 'The AI action could not be completed.');
    } finally {
      setActionLoading(false);
    }
  };

  const loadIndexStatus = async () => {
    try {
      const statusData = await fetchRepositoryIndexStatus(id);
      setIndexStatus(statusData);
    } catch (err) {
      console.error('Failed to fetch index status:', err);
    }
  };

  useEffect(() => {
    if (id) {
      loadRepository();
      loadIndexStatus();
    }
  }, [id]);

  useEffect(() => {
    const filePath = searchParams.get('file');
    if (!filePath || !repoData?.tree) return;
    const findFile = (nodes) => nodes.reduce((found, node) => found || (
      node.type === 'file' && node.path === filePath ? node : findFile(node.children || [])
    ), null);
    const sourceFile = findFile(repoData.tree);
    if (sourceFile) handleSelectFile(sourceFile);
  }, [repoData, searchParams]);

  // Poll indexing status if in progress
  useEffect(() => {
    let interval = null;
    if (indexStatus && indexStatus.status === 'indexing') {
      interval = setInterval(() => {
        loadIndexStatus();
      }, 2000);
    }
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [indexStatus]);

  const handleSelectFile = async (node) => {
    if (node.type !== 'file' || !node.id) return;
    setSelectedFile(node);
    try {
      setLoadingFile(true);
      const contentData = await fetchFileContent(id, node.id);
      setFileContentData(contentData);
    } catch (err) {
      console.error('Failed to load file content:', err);
      setFileContentData({
        ...node,
        content: `// Error loading file content: ${err.message}`
      });
    } finally {
      setLoadingFile(false);
    }
  };

  const handleDelete = async () => {
    if (window.confirm(`Are you sure you want to delete repository "${repoData?.name}"?`)) {
      try {
        await deleteRepository(id);
        navigate('/');
      } catch {
        alert('Failed to delete repository');
      }
    }
  };

  if (loadingRepo) {
    return (
      <div className="min-h-[calc(100vh-8rem)] flex items-center justify-center">
        <div className="flex flex-col items-center space-y-3">
          <div className="w-10 h-10 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin"></div>
          <p className="text-sm font-medium text-slate-500 dark:text-slate-400">Loading Repository Dashboard...</p>
        </div>
      </div>
    );
  }

  if (error || !repoData) {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center">
        <div className="w-12 h-12 rounded-2xl bg-red-50 dark:bg-red-950/60 text-red-500 flex items-center justify-center mx-auto mb-4">
          <AlertCircle className="w-6 h-6" />
        </div>
        <h2 className="text-xl font-bold text-slate-900 dark:text-white mb-2">Repository Not Found</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400 mb-6">{error || 'The requested repository could not be located.'}</p>
        <Link
          to="/"
          className="inline-flex items-center space-x-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-sm transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Landing Page</span>
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm">
        <div className="flex items-center space-x-4">
          <div className="p-3 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400">
            {repoData.source_type === 'github' ? <Globe className="w-6 h-6" /> : <Archive className="w-6 h-6" />}
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
                {repoData.name}
              </h1>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300">
                {repoData.status}
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-1 flex items-center space-x-2">
              <span>Source: <strong className="capitalize">{repoData.source_type}</strong></span>
              {repoData.source_url && (
                <>
                  <span>•</span>
                  <a href={repoData.source_url} target="_blank" rel="noopener noreferrer" className="text-indigo-500 hover:underline truncate max-w-xs">
                    {repoData.source_url}
                  </a>
                </>
              )}
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          <Link
            to={`/repositories/${id}/search`}
            className="flex items-center space-x-2 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-md shadow-indigo-500/20 transition-all"
          >
            <Search className="w-4 h-4" />
            <span>Semantic Code Search</span>
          </Link>

          <Link
            to={`/repository/${id}/chat`}
            className="flex items-center space-x-2 px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-700 dark:bg-white dark:hover:bg-slate-200 dark:text-slate-900 text-white text-xs font-semibold shadow-md transition-all"
          >
            <Sparkles className="w-4 h-4" />
            <span>Ask CodeMind</span>
          </Link>

          <button
            onClick={loadRepository}
            className="p-2 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors"
            title="Refresh repository"
          >
            <RefreshCw className="w-4 h-4" />
          </button>

          <button
            onClick={handleDelete}
            className="flex items-center space-x-1.5 px-3 py-2 rounded-lg bg-red-50 dark:bg-red-950/50 border border-red-200 dark:border-red-800 text-red-600 dark:text-red-400 hover:bg-red-100 dark:hover:bg-red-900/50 text-xs font-semibold transition-colors"
          >
            <Trash2 className="w-4 h-4" />
            <span>Delete Repo</span>
          </button>
        </div>
      </div>

      {/* Indexing Status Progress Banner */}
      {indexStatus && (
        <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-center space-x-3">
            {indexStatus.status === 'indexing' ? (
              <Loader2 className="w-5 h-5 text-indigo-500 animate-spin shrink-0" />
            ) : indexStatus.status === 'completed' ? (
              <CheckCircle2 className="w-5 h-5 text-emerald-500 shrink-0" />
            ) : (
              <Sparkles className="w-5 h-5 text-amber-500 shrink-0" />
            )}

            <div>
              <div className="text-xs font-bold text-slate-800 dark:text-slate-200 flex items-center space-x-2">
                <span>
                  {indexStatus.status === 'indexing' ? 'Indexing repository...' : 'Semantic Indexing Status'}
                </span>
                <span className="px-2 py-0.5 rounded text-[10px] font-mono uppercase bg-indigo-50 dark:bg-indigo-950 text-indigo-600 font-bold">
                  {indexStatus.status}
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                {indexStatus.files_processed} / {indexStatus.total_files || repoData.total_files} files processed • {indexStatus.chunks_created} AST chunks created • {indexStatus.embeddings_generated} vector embeddings
              </p>
            </div>
          </div>

          <div className="w-full sm:w-48 flex flex-col items-end space-y-1">
            <div className="w-full h-2 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
              <div
                style={{ width: `${indexStatus.progress_percentage || 0}%` }}
                className="h-full bg-indigo-600 transition-all duration-300"
              />
            </div>
            <span className="text-[11px] font-mono font-bold text-slate-500">
              {indexStatus.progress_percentage || 0}% complete
            </span>
          </div>
        </div>
      )}

      <div className="flex items-center gap-1 border-b border-slate-200 dark:border-slate-800">
        {[['overview', 'Overview'], ['explorer', 'Explorer'], ['intelligence', 'Intelligence']].map(([tab, label]) => (
          <button key={tab} onClick={() => setActiveTab(tab)} className={`px-4 py-3 text-xs font-bold border-b-2 transition-colors ${activeTab === tab ? 'border-indigo-500 text-indigo-600' : 'border-transparent text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'}`}>
            {label}
          </button>
        ))}
      </div>

      {actionResult && (
        <div className="rounded-xl border border-indigo-200 bg-indigo-50 p-4 text-sm leading-6 text-slate-700 dark:border-indigo-900 dark:bg-indigo-950/30 dark:text-slate-200">
          <div className="mb-2 flex items-center justify-between text-xs font-bold uppercase tracking-wider text-indigo-600"><span>AI action result</span><button onClick={() => setActionResult(null)} className="text-slate-400">Close</button></div>
          <div className="whitespace-pre-wrap">{actionResult}</div>
        </div>
      )}

      {activeTab === 'intelligence' && dashboard && (
        <section className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
          <div className="space-y-6">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">Project Summary</h2>
              <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-slate-600 dark:text-slate-300">{dashboard.summary}</p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">Technologies detected</h2>
              <div className="mt-3 flex flex-wrap gap-2">{dashboard.technologies.length ? dashboard.technologies.map((technology) => <span key={technology.name} title={technology.evidence.join(', ')} className="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700 dark:bg-slate-800 dark:text-slate-200">{technology.name}</span>) : <span className="text-sm text-slate-400">No technology evidence detected.</span>}</div>
            </div>
          </div>
          <div className="space-y-6">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">Important files</h2>
              <div className="mt-3 space-y-3">{dashboard.important_files.map((group) => <div key={group.role}><div className="text-[11px] font-bold uppercase tracking-wider text-indigo-500">{group.role}</div><div className="mt-1 space-y-1 text-xs text-slate-600 dark:text-slate-300">{group.files.map((file) => <button key={file} onClick={() => { setActiveTab('explorer'); setFileQuery(file); }} className="block max-w-full truncate text-left hover:text-indigo-500">{file}</button>)}</div></div>)}</div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">Quick AI actions</h2>
              <div className="mt-3 grid grid-cols-2 gap-2">{['Explain Repository', 'Explain Architecture', 'Explain Authentication', 'Find APIs', 'Generate Documentation', 'Analyze Code Quality'].map((action) => <button key={action} disabled={actionLoading} onClick={() => runQuickAction(`${action}. Use only repository evidence and cite relevant files.`)} className="rounded-md border border-slate-200 px-3 py-2 text-left text-xs font-semibold text-slate-600 hover:border-indigo-300 hover:text-indigo-600 disabled:opacity-50 dark:border-slate-700 dark:text-slate-300">{action}</button>)}</div>
            </div>
          </div>
        </section>
      )}

      {/* Extended Metrics Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
        <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center space-x-3">
          <div className="p-2.5 rounded-lg bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600">
            <Files className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xl font-bold text-slate-900 dark:text-white">{repoData.total_files}</div>
            <div className="text-[11px] text-slate-400 font-medium">Files</div>
          </div>
        </div>

        <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center space-x-3">
          <div className="p-2.5 rounded-lg bg-emerald-50 dark:bg-emerald-950/60 text-emerald-600">
            <Hash className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xl font-bold text-slate-900 dark:text-white">{repoData.total_lines}</div>
            <div className="text-[11px] text-slate-400 font-medium">Code Lines</div>
          </div>
        </div>

        <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center space-x-3">
          <div className="p-2.5 rounded-lg bg-purple-50 dark:bg-purple-950/60 text-purple-600">
            <Boxes className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xl font-bold text-slate-900 dark:text-white">{repoData.total_classes}</div>
            <div className="text-[11px] text-slate-400 font-medium">Classes</div>
          </div>
        </div>

        <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center space-x-3">
          <div className="p-2.5 rounded-lg bg-blue-50 dark:bg-blue-950/60 text-blue-600">
            <ListFilter className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xl font-bold text-slate-900 dark:text-white">{repoData.total_functions}</div>
            <div className="text-[11px] text-slate-400 font-medium">Functions</div>
          </div>
        </div>

        <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center space-x-3">
          <div className="p-2.5 rounded-lg bg-emerald-50 dark:bg-emerald-950/60 text-emerald-600">
            <Globe className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xl font-bold text-slate-900 dark:text-white">{repoData.total_apis}</div>
            <div className="text-[11px] text-slate-400 font-medium">REST APIs</div>
          </div>
        </div>

        <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center space-x-3">
          <div className="p-2.5 rounded-lg bg-amber-50 dark:bg-amber-950/60 text-amber-600">
            <ImportIcon className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xl font-bold text-slate-900 dark:text-white">{repoData.total_imports}</div>
            <div className="text-[11px] text-slate-400 font-medium">Imports</div>
          </div>
        </div>
      </div>

      {/* Language Distribution Bar Chart */}
      {activeTab !== 'explorer' && <LanguageDistribution languages={repoData.languages} languageStats={dashboard?.languages} />}

      {/* Main Workspace Grid: Left File Tree | Right Code Viewer */}
      {(activeTab === 'overview' || activeTab === 'explorer') && <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 min-h-[550px]">
        {/* Left Tree Explorer Panel */}
        <div className="lg:col-span-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4 shadow-sm flex flex-col">
          <div className="flex items-center justify-between pb-3 mb-3 border-b border-slate-100 dark:border-slate-800">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 flex items-center space-x-1.5">
              <FolderGit2 className="w-4 h-4 text-indigo-500" />
              <span>Repository Tree</span>
            </span>
            <span className="text-xs text-slate-400 font-mono">
              {repoData.total_files} items
            </span>
          </div>

          <div className="mb-3 grid grid-cols-[1fr_auto] gap-2">
            <input value={fileQuery} onChange={(event) => setFileQuery(event.target.value)} placeholder="Search files" className="min-w-0 rounded-md border border-slate-200 bg-slate-50 px-2.5 py-2 text-xs outline-none focus:border-indigo-400 dark:border-slate-700 dark:bg-slate-950" />
            <select value={languageFilter} onChange={(event) => setLanguageFilter(event.target.value)} className="max-w-32 rounded-md border border-slate-200 bg-slate-50 px-2 text-xs dark:border-slate-700 dark:bg-slate-950">
              <option value="all">All languages</option>
              {Object.keys(repoData.languages || {}).sort().map((language) => <option key={language} value={language}>{language}</option>)}
            </select>
          </div>

          <FileTree
            tree={filteredTree}
            onSelectFile={handleSelectFile}
            selectedFileId={selectedFile?.id}
          />
        </div>

        {/* Right Code Viewer & Structural Outline Panel */}
        <div className="lg:col-span-8">
          <FileViewer
            fileData={fileContentData}
            isLoading={loadingFile}
            targetLine={searchParams.get('line')}
          />
        </div>
      </div>}
    </div>
  );
}
