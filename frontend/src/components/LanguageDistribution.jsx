import React from 'react';

const LANGUAGE_COLORS = {
  Python: '#3572A5',
  Java: '#b07219',
  JavaScript: '#f1e05a',
  'JavaScript (React)': '#61dafb',
  TypeScript: '#3178c6',
  'TypeScript (React)': '#3178c6',
  'C++': '#f34b7d',
  C: '#555555',
  HTML: '#e34c26',
  CSS: '#563d7c',
  JSON: '#292929',
  Markdown: '#083fa1',
  YAML: '#cb171e',
  Shell: '#89e051',
  Docker: '#384d54',
  Other: '#94a3b8',
};

export default function LanguageDistribution({ languages, languageStats }) {
  if (!languages || Object.keys(languages).length === 0) {
    return null;
  }

  const total = Object.values(languages).reduce((sum, val) => sum + val, 0);
  const langList = Object.entries(languages).map(([lang, count]) => ({
    name: lang,
    count,
    lines: languageStats?.find((item) => item.language === lang)?.lines || 0,
    percentage: Math.round((count / total) * 100 * 10) / 10,
    color: LANGUAGE_COLORS[lang] || '#6366f1',
  })).sort((a, b) => b.count - a.count);

  return (
    <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          Language Distribution
        </h3>
        <span className="text-xs text-slate-400 font-mono">{langList.length} languages detected</span>
      </div>

      {/* Stacked Progress Bar */}
      <div className="h-3 w-full bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden flex">
        {langList.map((lang) => (
          <div
            key={lang.name}
            style={{ width: `${lang.percentage}%`, backgroundColor: lang.color }}
            className="h-full transition-all hover:opacity-80"
            title={`${lang.name}: ${lang.percentage}% (${lang.count} files)`}
          />
        ))}
      </div>

      {/* Language Pills Legend */}
      <div className="flex flex-wrap gap-x-4 gap-y-2 pt-1 text-xs">
        {langList.map((lang) => (
          <div key={lang.name} className="flex items-center space-x-1.5">
            <span
              className="w-2.5 h-2.5 rounded-full shrink-0"
              style={{ backgroundColor: lang.color }}
            />
            <span className="font-semibold text-slate-700 dark:text-slate-200">{lang.name}</span>
            <span className="text-slate-400 dark:text-slate-500 font-mono">
              {lang.percentage}% · {lang.count} files · {lang.lines} lines
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
