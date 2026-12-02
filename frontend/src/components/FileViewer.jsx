import React, { useEffect, useState, useRef } from 'react';
import { 
  FileCode, 
  Copy, 
  Check, 
  Hash, 
  HardDrive, 
  FileText,
  Boxes,
  Code2,
  Import as ImportIcon,
  Globe,
  ListFilter
} from 'lucide-react';

export default function FileViewer({ fileData, isLoading, targetLine }) {
  const [copied, setCopied] = useState(false);
  const [activeTab, setActiveTab] = useState('code'); // 'code', 'classes', 'functions', 'imports', 'endpoints'
  const codeContainerRef = useRef(null);

  const handleCopy = () => {
    if (fileData?.content) {
      navigator.clipboard.writeText(fileData.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const jumpToLine = (lineNumber) => {
    setActiveTab('code');
    setTimeout(() => {
      if (codeContainerRef.current) {
        const lineEl = codeContainerRef.current.querySelector(`[data-line="${lineNumber}"]`);
        if (lineEl) {
          lineEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
          lineEl.classList.add('bg-indigo-500/30');
          setTimeout(() => lineEl.classList.remove('bg-indigo-500/30'), 2500);
        }
      }
    }, 100);
  };

  useEffect(() => {
    if (fileData && targetLine) jumpToLine(Number(targetLine));
  }, [fileData, targetLine]);

  if (isLoading) {
    return (
      <div className="h-full flex items-center justify-center p-12 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl">
        <div className="flex flex-col items-center space-y-3">
          <div className="w-8 h-8 border-4 border-indigo-500 border-t-transparent rounded-full animate-spin"></div>
          <p className="text-sm font-medium text-slate-500 dark:text-slate-400">Parsing AST code structure...</p>
        </div>
      </div>
    );
  }

  if (!fileData) {
    return (
      <div className="h-full flex items-center justify-center p-12 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl">
        <div className="flex flex-col items-center text-center space-y-3 max-w-sm">
          <div className="w-12 h-12 rounded-2xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-500 flex items-center justify-center">
            <FileCode className="w-6 h-6" />
          </div>
          <h3 className="text-base font-semibold text-slate-800 dark:text-slate-200">No File Selected</h3>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Select any file from the repository tree on the left to inspect its code structure, classes, functions, and endpoints.
          </p>
        </div>
      </div>
    );
  }

  const lines = fileData.content ? fileData.content.split('\n') : [];
  const classes = fileData.classes || [];
  const functions = fileData.functions || [];
  const imports = fileData.imports || [];
  const endpoints = fileData.api_endpoints || [];

  const formatBytes = (bytes) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  };

  const getMethodBadgeColor = (method) => {
    switch (method.toUpperCase()) {
      case 'GET': return 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300';
      case 'POST': return 'bg-indigo-100 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300';
      case 'PUT': return 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300';
      case 'DELETE': return 'bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-300';
      default: return 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300';
    }
  };

  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden shadow-sm flex flex-col h-full">
      {/* File Header */}
      <div className="px-4 py-3 bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between flex-wrap gap-2">
        <div className="flex items-center space-x-2 min-w-0">
          <FileText className="w-4 h-4 text-indigo-500 shrink-0" />
          <span className="font-mono text-sm font-semibold text-slate-800 dark:text-slate-200 truncate">
            {fileData.path}
          </span>
          <span className="px-2 py-0.5 text-xs rounded-full font-medium bg-indigo-100 dark:bg-indigo-950/80 text-indigo-700 dark:text-indigo-300">
            {fileData.language}
          </span>
        </div>

        <div className="flex items-center space-x-4">
          <div className="flex items-center space-x-3 text-xs text-slate-500 dark:text-slate-400">
            <span className="flex items-center space-x-1">
              <Hash className="w-3.5 h-3.5" />
              <span>{fileData.line_count} lines</span>
            </span>
            <span className="flex items-center space-x-1">
              <HardDrive className="w-3.5 h-3.5" />
              <span>{formatBytes(fileData.size)}</span>
            </span>
          </div>

          <button
            onClick={handleCopy}
            className="flex items-center space-x-1 px-2.5 py-1 text-xs rounded-md bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-600 transition-colors"
          >
            {copied ? (
              <>
                <Check className="w-3.5 h-3.5 text-emerald-500" />
                <span className="text-emerald-500 font-medium">Copied!</span>
              </>
            ) : (
              <>
                <Copy className="w-3.5 h-3.5" />
                <span>Copy</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Structural Outline Navigation Tabs */}
      <div className="flex border-b border-slate-200 dark:border-slate-800 bg-slate-100/50 dark:bg-slate-900/50 px-4 text-xs font-semibold overflow-x-auto">
        <button
          onClick={() => setActiveTab('code')}
          className={`py-2.5 px-3 border-b-2 transition-colors flex items-center space-x-1.5 whitespace-nowrap ${
            activeTab === 'code'
              ? 'border-indigo-600 text-indigo-600 dark:text-indigo-400'
              : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400'
          }`}
        >
          <Code2 className="w-3.5 h-3.5" />
          <span>Source Code</span>
        </button>

        {classes.length > 0 && (
          <button
            onClick={() => setActiveTab('classes')}
            className={`py-2.5 px-3 border-b-2 transition-colors flex items-center space-x-1.5 whitespace-nowrap ${
              activeTab === 'classes'
                ? 'border-indigo-600 text-indigo-600 dark:text-indigo-400'
                : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400'
            }`}
          >
            <Boxes className="w-3.5 h-3.5 text-purple-500" />
            <span>Classes ({classes.length})</span>
          </button>
        )}

        {functions.length > 0 && (
          <button
            onClick={() => setActiveTab('functions')}
            className={`py-2.5 px-3 border-b-2 transition-colors flex items-center space-x-1.5 whitespace-nowrap ${
              activeTab === 'functions'
                ? 'border-indigo-600 text-indigo-600 dark:text-indigo-400'
                : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400'
            }`}
          >
            <ListFilter className="w-3.5 h-3.5 text-indigo-500" />
            <span>Functions ({functions.length})</span>
          </button>
        )}

        {endpoints.length > 0 && (
          <button
            onClick={() => setActiveTab('endpoints')}
            className={`py-2.5 px-3 border-b-2 transition-colors flex items-center space-x-1.5 whitespace-nowrap ${
              activeTab === 'endpoints'
                ? 'border-indigo-600 text-indigo-600 dark:text-indigo-400'
                : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400'
            }`}
          >
            <Globe className="w-3.5 h-3.5 text-emerald-500" />
            <span>REST APIs ({endpoints.length})</span>
          </button>
        )}

        {imports.length > 0 && (
          <button
            onClick={() => setActiveTab('imports')}
            className={`py-2.5 px-3 border-b-2 transition-colors flex items-center space-x-1.5 whitespace-nowrap ${
              activeTab === 'imports'
                ? 'border-indigo-600 text-indigo-600 dark:text-indigo-400'
                : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400'
            }`}
          >
            <ImportIcon className="w-3.5 h-3.5 text-amber-500" />
            <span>Imports ({imports.length})</span>
          </button>
        )}
      </div>

      {/* Tab Panels Content */}
      <div className="flex-1 overflow-auto max-h-[calc(100vh-340px)]">
        {activeTab === 'code' && (
          <div ref={codeContainerRef} className="bg-slate-900 text-slate-100 font-mono text-xs p-4 flex">
            {/* Line Numbers Column */}
            <div className="select-none text-slate-600 text-right pr-4 border-r border-slate-800">
              {lines.map((_, i) => (
                <div key={i}>{i + 1}</div>
              ))}
            </div>

            {/* Code Content Column */}
            <div className="pl-4 whitespace-pre overflow-x-auto text-slate-200 w-full">
              {lines.map((line, i) => (
                <div key={i} data-line={i + 1} className="transition-colors rounded px-1">
                  {line || ' '}
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'classes' && (
          <div className="p-4 space-y-2">
            {classes.map((cls) => (
              <div
                key={cls.id}
                onClick={() => jumpToLine(cls.start_line)}
                className="p-3 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/40 hover:border-indigo-500 cursor-pointer transition-colors flex items-center justify-between"
              >
                <div>
                  <div className="font-mono text-sm font-bold text-indigo-600 dark:text-indigo-400">
                    class {cls.name}
                  </div>
                  {cls.superclasses && (
                    <div className="text-xs text-slate-400 mt-0.5">
                      Extends: {cls.superclasses}
                    </div>
                  )}
                </div>
                <span className="text-xs px-2 py-0.5 rounded bg-indigo-50 dark:bg-indigo-950 text-indigo-600 font-mono">
                  Line {cls.start_line} - {cls.end_line}
                </span>
              </div>
            ))}
          </div>
        )}

        {activeTab === 'functions' && (
          <div className="p-4 space-y-2">
            {functions.map((fn) => (
              <div
                key={fn.id}
                onClick={() => jumpToLine(fn.start_line)}
                className="p-3 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/40 hover:border-indigo-500 cursor-pointer transition-colors flex items-center justify-between"
              >
                <div>
                  <div className="font-mono text-sm font-semibold text-slate-800 dark:text-slate-200 flex items-center space-x-2">
                    {fn.class_name && (
                      <span className="text-slate-400">{fn.class_name}.</span>
                    )}
                    <span className="text-indigo-600 dark:text-indigo-400">{fn.name}</span>
                    <span className="text-slate-400 text-xs">({fn.parameters || ''})</span>
                  </div>
                  {fn.decorators && (
                    <div className="text-[11px] font-mono text-purple-600 dark:text-purple-400 mt-1">
                      {fn.decorators}
                    </div>
                  )}
                </div>
                <span className="text-xs px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-mono">
                  Line {fn.start_line} - {fn.end_line}
                </span>
              </div>
            ))}
          </div>
        )}

        {activeTab === 'endpoints' && (
          <div className="p-4 space-y-2">
            {endpoints.map((ep) => (
              <div
                key={ep.id}
                className="p-3 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/40 flex items-center justify-between"
              >
                <div className="flex items-center space-x-3">
                  <span className={`px-2.5 py-1 rounded text-xs font-extrabold uppercase font-mono ${getMethodBadgeColor(ep.http_method)}`}>
                    {ep.http_method}
                  </span>
                  <span className="font-mono text-sm font-semibold text-slate-800 dark:text-slate-200">
                    {ep.path}
                  </span>
                </div>
                {ep.function_name && (
                  <span className="text-xs text-slate-400 font-mono">
                    Handler: {ep.function_name}
                  </span>
                )}
              </div>
            ))}
          </div>
        )}

        {activeTab === 'imports' && (
          <div className="p-4 grid grid-cols-1 sm:grid-cols-2 gap-2">
            {imports.map((imp) => (
              <div
                key={imp.id}
                className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/40 text-xs font-mono text-slate-700 dark:text-slate-300 truncate"
              >
                {imp.imported_module}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
