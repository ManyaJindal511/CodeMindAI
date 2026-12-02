import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { 
  Cpu, 
  FolderGit2, 
  Zap, 
  Code2, 
  Layers, 
  ShieldCheck, 
  ArrowRight,
  Sparkles,
  Search,
  FileCode2,
  Trash2
} from 'lucide-react';
import { fetchRepositories, deleteRepository } from '../services/api';

export default function LandingPage() {
  const [recentRepos, setRecentRepos] = useState([]);
  const loadRecent = async () => {
    try {
      const data = await fetchRepositories();
      setRecentRepos(data);
    } catch {
      console.error('Failed to load recent repos');
    }
  };

  useEffect(() => {
    loadRecent();
  }, []);

  const handleDelete = async (e, id) => {
    e.preventDefault();
    e.stopPropagation();
    if (window.confirm('Are you sure you want to delete this ingested repository?')) {
      try {
        await deleteRepository(id);
        setRecentRepos(recentRepos.filter(r => r.id !== id));
      } catch {
        alert('Failed to delete repository');
      }
    }
  };

  const features = [
    {
      icon: <FolderGit2 className="w-6 h-6 text-indigo-500" />,
      title: "Dual Repository Ingestion",
      description: "Upload repository ZIP archives or import directly from public GitHub URL repositories instantly."
    },
    {
      icon: <Code2 className="w-6 h-6 text-purple-500" />,
      title: "Multi-Language Parser",
      description: "Automatically scans, filters binary files, ignores build artifacts, and calculates exact line metrics."
    },
    {
      icon: <Layers className="w-6 h-6 text-pink-500" />,
      title: "Interactive Directory Tree",
      description: "Explore complete source code structures with expandable folder trees and instant file previewing."
    },
    {
      icon: <ShieldCheck className="w-6 h-6 text-emerald-500" />,
      title: "Zero Execution Security",
      description: "Strict isolation prevents unsafe code execution, featuring path-traversal (ZipSlip) protection."
    }
  ];

  return (
    <div className="min-h-[calc(100vh-4rem)] flex flex-col justify-between">
      {/* Hero Section */}
      <section className="relative pt-12 pb-20 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto text-center overflow-hidden">
        {/* Glow backdrop decorative effect */}
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[350px] bg-gradient-to-tr from-indigo-500/20 via-purple-500/20 to-pink-500/20 blur-3xl rounded-full -z-10 pointer-events-none" />

        {/* <div className="inline-flex items-center space-x-2 px-3 py-1.5 rounded-full bg-indigo-50 dark:bg-indigo-950/80 border border-indigo-200 dark:border-indigo-800/60 text-indigo-700 dark:text-indigo-300 text-xs font-semibold mb-6 shadow-sm"> */}
          {/* <Sparkles className="w-3.5 h-3.5" /> */}
          {/* <span>Milestone 1: Project Foundation & Ingestion Engine</span> */}
        {/* </div> */}

        <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-slate-900 dark:text-white max-w-4xl mx-auto leading-tight">
          Understand Any Codebase with{' '}
          <span className="bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-500 bg-clip-text text-transparent">
            AI Precision
          </span>
        </h1>

        <p className="mt-6 text-lg sm:text-xl text-slate-600 dark:text-slate-300 max-w-2xl mx-auto leading-relaxed">
          CodeMind AI parses, scans, and indexes your software repositories. Ingest public GitHub repositories or local ZIP files and explore your code structure seamlessly.
        </p>

        <div className="mt-10 flex flex-col sm:flex-row items-center justify-center gap-4">
          <Link
            to="/import"
            className="w-full sm:w-auto px-8 py-3.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold shadow-lg shadow-indigo-500/25 hover:shadow-indigo-500/40 transition-all flex items-center justify-center space-x-2 group"
          >
            <span>Analyze Repository</span>
            <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
          </Link>
        </div>

        {/* Feature Cards Grid */}
        <div className="mt-20 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 text-left">
          {features.map((feat, idx) => (
            <div 
              key={idx}
              className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm hover:shadow-md transition-shadow"
            >
              <div className="w-12 h-12 rounded-xl bg-slate-100 dark:bg-slate-800/80 flex items-center justify-center mb-4">
                {feat.icon}
              </div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white mb-2">
                {feat.title}
              </h3>
              <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                {feat.description}
              </p>
            </div>
          ))}
        </div>

        {/* Ingested Repositories Section */}
        {recentRepos.length > 0 && (
          <div className="mt-20 text-left">
            <h2 className="text-2xl font-bold text-slate-900 dark:text-white mb-6 flex items-center space-x-2">
              <FolderGit2 className="w-6 h-6 text-indigo-500" />
              <span>Ingested Repositories</span>
            </h2>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {recentRepos.map((repo) => (
                <Link
                  key={repo.id}
                  to={`/repositories/${repo.id}`}
                  className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-indigo-500 dark:hover:border-indigo-500/60 shadow-sm hover:shadow-md transition-all group relative"
                >
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center space-x-3">
                      <div className="p-2.5 rounded-lg bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400">
                        <FileCode2 className="w-5 h-5" />
                      </div>
                      <div>
                        <h3 className="font-bold text-slate-900 dark:text-white group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors">
                          {repo.name}
                        </h3>
                        <span className="text-xs text-slate-400 uppercase tracking-wider font-semibold">
                          {repo.source_type}
                        </span>
                      </div>
                    </div>

                    <button
                      onClick={(e) => handleDelete(e, repo.id)}
                      className="p-1.5 rounded-md hover:bg-red-50 dark:hover:bg-red-950/50 text-slate-400 hover:text-red-600 transition-colors"
                      title="Delete Repository"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>

                  <div className="grid grid-cols-3 gap-2 py-3 border-y border-slate-100 dark:border-slate-800/60 text-center text-xs">
                    <div>
                      <div className="font-bold text-slate-800 dark:text-slate-200">{repo.total_files}</div>
                      <div className="text-slate-400">Total Files</div>
                    </div>
                    <div>
                      <div className="font-bold text-slate-800 dark:text-slate-200">{repo.source_files}</div>
                      <div className="text-slate-400">Source</div>
                    </div>
                    <div>
                      <div className="font-bold text-slate-800 dark:text-slate-200">{repo.total_lines}</div>
                      <div className="text-slate-400">Lines</div>
                    </div>
                  </div>

                  <div className="mt-4 flex items-center justify-between text-xs text-indigo-600 dark:text-indigo-400 font-medium">
                    <span>View Dashboard</span>
                    <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
                  </div>
                </Link>
              ))}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
