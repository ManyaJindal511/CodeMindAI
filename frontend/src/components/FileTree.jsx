import React, { useState } from 'react';
import { 
  Folder, 
  FolderOpen, 
  FileText, 
  FileCode, 
  ChevronRight, 
  ChevronDown,
  FileJson,
  FileSpreadsheet
} from 'lucide-react';

const getFileIcon = (filename) => {
  const ext = filename.split('.').pop().toLowerCase();
  
  if (['js', 'jsx', 'ts', 'tsx', 'py', 'java', 'cpp', 'c', 'h', 'go', 'rs', 'php'].includes(ext)) {
    return <FileCode className="w-4 h-4 text-indigo-500 dark:text-indigo-400 shrink-0" />;
  }
  if (['json', 'xml', 'yml', 'yaml'].includes(ext)) {
    return <FileJson className="w-4 h-4 text-amber-500 dark:text-amber-400 shrink-0" />;
  }
  if (['md', 'txt', 'rst'].includes(ext)) {
    return <FileText className="w-4 h-4 text-emerald-500 dark:text-emerald-400 shrink-0" />;
  }
  return <FileText className="w-4 h-4 text-slate-400 shrink-0" />;
};

function TreeNode({ node, onSelectFile, selectedFileId, depth = 0 }) {
  const [isOpen, setIsOpen] = useState(depth < 1); // Expand top-level folders by default

  if (node.type === 'directory') {
    return (
      <div>
        <div
          onClick={() => setIsOpen(!isOpen)}
          style={{ paddingLeft: `${depth * 16 + 8}px` }}
          className="flex items-center space-x-2 py-1.5 px-2 rounded-md hover:bg-slate-100 dark:hover:bg-slate-800/60 cursor-pointer text-slate-700 dark:text-slate-300 select-none text-sm transition-colors"
        >
          <span className="text-slate-400 hover:text-slate-600">
            {isOpen ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
          </span>
          {isOpen ? (
            <FolderOpen className="w-4 h-4 text-indigo-500 shrink-0" />
          ) : (
            <Folder className="w-4 h-4 text-indigo-400 shrink-0" />
          )}
          <span className="font-medium truncate">{node.name}</span>
        </div>
        
        {isOpen && node.children && (
          <div>
            {node.children.map((child, index) => (
              <TreeNode
                key={child.path || index}
                node={child}
                onSelectFile={onSelectFile}
                selectedFileId={selectedFileId}
                depth={depth + 1}
              />
            ))}
          </div>
        )}
      </div>
    );
  }

  // File item
  const isSelected = selectedFileId === node.id;

  return (
    <div
      onClick={() => onSelectFile(node)}
      style={{ paddingLeft: `${depth * 16 + 24}px` }}
      className={`flex items-center justify-between py-1.5 px-2 rounded-md cursor-pointer text-sm transition-colors ${
        isSelected
          ? 'bg-indigo-600 text-white font-medium shadow-sm'
          : 'hover:bg-slate-100 dark:hover:bg-slate-800/60 text-slate-600 dark:text-slate-300'
      }`}
    >
      <div className="flex items-center space-x-2 truncate">
        {getFileIcon(node.name)}
        <span className="truncate">{node.name}</span>
      </div>
      
      {node.line_count > 0 && (
        <span className={`text-[11px] px-1.5 py-0.5 rounded ${
          isSelected ? 'text-indigo-200' : 'text-slate-400 dark:text-slate-500'
        }`}>
          {node.line_count} L
        </span>
      )}
    </div>
  );
}

export default function FileTree({ tree, onSelectFile, selectedFileId }) {
  if (!tree || tree.length === 0) {
    return (
      <div className="p-4 text-center text-sm text-slate-400">
        No files detected in repository.
      </div>
    );
  }

  return (
    <div className="space-y-0.5 overflow-y-auto max-h-[calc(100vh-280px)] pr-1">
      {tree.map((node, index) => (
        <TreeNode
          key={node.path || index}
          node={node}
          onSelectFile={onSelectFile}
          selectedFileId={selectedFileId}
          depth={0}
        />
      ))}
    </div>
  );
}
