import React from 'react';
import { Cpu } from 'lucide-react';

export default function Footer() {
  return (
    <footer className="border-t border-slate-200 dark:border-slate-800 py-8 bg-white dark:bg-slate-900 text-slate-500 dark:text-slate-400 transition-colors">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex items-center space-x-2">
          <Cpu className="w-5 h-5 text-indigo-500" />
          <span className="font-semibold text-slate-800 dark:text-slate-200">CodeMind AI</span>
          {/* <span className="text-sm">— Milestone 1: Project Foundation & Repository Ingestion</span> */}
        </div>
        
        {/* <div className="text-sm text-slate-400">
          Built with React, Vite, Tailwind CSS, FastAPI & SQLAlchemy.
        </div> */}
      </div>
    </footer>
  );
}
