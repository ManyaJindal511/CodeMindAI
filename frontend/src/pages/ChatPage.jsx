import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { AlertCircle, ArrowLeft, Bot, ChevronRight, FileCode2, Loader2, Send, Sparkles, User } from 'lucide-react';
import { chatWithRepository, fetchRepositoryById } from '../services/api';

const suggestedQuestions = [
  'What does this project do?',
  'Explain the architecture.',
  'How does authentication work?',
  'Where is the database configured?',
  'How does the login request flow through the application?',
  'What files are responsible for user registration?',
];

function MarkdownMessage({ content }) {
  const parts = content.split(/(```[\s\S]*?```)/g);
  return (
    <div className="space-y-3 text-sm leading-7 whitespace-pre-wrap">
      {parts.map((part, index) => part.startsWith('```') ? (
        <pre key={index} className="overflow-x-auto rounded-lg bg-slate-950 p-4 text-xs leading-5 text-slate-200"><code>{part.replace(/^```\w*\n?/, '').replace(/```$/, '')}</code></pre>
      ) : <span key={index}>{part}</span>)}
    </div>
  );
}

export default function ChatPage() {
  const { id } = useParams();
  const [repoName, setRepoName] = useState('Repository');
  const [conversationId, setConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchRepositoryById(id).then((data) => setRepoName(data.name)).catch(() => setRepoName('Repository'));
  }, [id]);

  const ask = async (event, question = draft) => {
    event?.preventDefault();
    if (!question.trim() || loading) return;
    setDraft('');
    setError(null);
    setMessages((current) => [...current, { role: 'user', content: question }]);
    setLoading(true);
    try {
      const response = await chatWithRepository(id, question.trim(), conversationId);
      setConversationId(response.conversation_id);
      setMessages((current) => [...current, { role: 'assistant', content: response.answer, sources: response.sources }]);
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to ask CodeMind right now.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto flex min-h-[calc(100vh-8rem)] max-w-6xl flex-col px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-6 flex items-center justify-between gap-4">
        <Link to={`/repositories/${id}`} className="inline-flex items-center gap-2 text-sm font-semibold text-slate-500 hover:text-indigo-600">
          <ArrowLeft className="h-4 w-4" /> Back to {repoName}
        </Link>
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-indigo-600"><Sparkles className="h-4 w-4" /> Repository intelligence</div>
      </div>

      <div className="grid flex-1 grid-cols-1 gap-6 lg:grid-cols-[240px_1fr]">
        <aside className="hidden lg:block">
          <p className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-400">Suggested questions</p>
          <div className="space-y-2">
            {suggestedQuestions.map((question) => <button key={question} onClick={() => ask(null, question)} className="w-full rounded-lg border border-slate-200 bg-white p-3 text-left text-xs leading-5 text-slate-600 transition hover:border-indigo-400 hover:text-indigo-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300"><span>{question}</span><ChevronRight className="mt-0.5 inline h-3.5 w-3.5 float-right" /></button>)}
          </div>
        </aside>

        <section className="flex min-h-[620px] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <header className="border-b border-slate-200 px-5 py-4 dark:border-slate-800"><h1 className="flex items-center gap-2 text-lg font-bold text-slate-900 dark:text-white"><Bot className="h-5 w-5 text-indigo-500" /> Ask about {repoName}</h1><p className="mt-1 text-xs text-slate-400">Answers are grounded in indexed repository code and include source locations.</p></header>
          <div className="flex-1 space-y-5 overflow-y-auto p-5">
            {messages.length === 0 && <div className="flex h-full min-h-[360px] flex-col items-center justify-center text-center"><div className="mb-4 rounded-2xl bg-indigo-50 p-4 text-indigo-600 dark:bg-indigo-950/50"><Bot className="h-8 w-8" /></div><h2 className="text-xl font-bold text-slate-900 dark:text-white">Understand your codebase</h2><p className="mt-2 max-w-md text-sm text-slate-500">Ask about architecture, request flows, identifiers, or implementation details.</p></div>}
            {messages.map((message, index) => <div key={`${message.role}-${index}`} className={`flex gap-3 ${message.role === 'user' ? 'justify-end' : ''}`}><div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${message.role === 'user' ? 'bg-slate-200 text-slate-600 dark:bg-slate-800 dark:text-slate-300' : 'bg-indigo-100 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-300'}`}>{message.role === 'user' ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}</div><div className={`max-w-[85%] rounded-xl px-4 py-3 ${message.role === 'user' ? 'bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-100' : 'text-slate-700 dark:text-slate-200'}`}><MarkdownMessage content={message.content} />{message.sources?.length > 0 && <div className="mt-4 border-t border-slate-200 pt-3 dark:border-slate-700"><p className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-400">Sources</p><div className="space-y-2">{message.sources.map((source) => <Link key={source.chunk_id} to={`/repositories/${id}?file=${encodeURIComponent(source.file_path)}&line=${source.start_line}`} className="flex items-start gap-2 rounded-lg bg-slate-50 p-2 text-xs text-indigo-600 hover:bg-indigo-50 dark:bg-slate-800/70 dark:text-indigo-300 dark:hover:bg-slate-800"><FileCode2 className="mt-0.5 h-3.5 w-3.5 shrink-0" /><span><strong>{source.file_path}</strong><br /><span className="text-slate-400">Lines {source.start_line}-{source.end_line}</span></span></Link>)}</div></div>}</div></div>)}
            {loading && <div className="flex items-center gap-3 text-sm text-slate-400"><div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-100 text-indigo-600 dark:bg-indigo-950/60"><Bot className="h-4 w-4" /></div><Loader2 className="h-4 w-4 animate-spin" /> Searching the repository...</div>}
          </div>
          {error && <div className="mx-5 mb-3 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300"><AlertCircle className="h-4 w-4" /> {error}</div>}
          <form onSubmit={ask} className="border-t border-slate-200 p-4 dark:border-slate-800"><div className="flex items-end gap-2 rounded-xl border border-slate-300 bg-slate-50 p-2 focus-within:border-indigo-500 dark:border-slate-700 dark:bg-slate-950"><textarea value={draft} onChange={(event) => setDraft(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); ask(event); } }} rows={2} placeholder="Ask a question about this repository..." className="min-h-12 flex-1 resize-none bg-transparent px-2 py-2 text-sm text-slate-900 outline-none placeholder:text-slate-400 dark:text-white" /><button type="submit" disabled={loading || !draft.trim()} aria-label="Send question" className="rounded-lg bg-indigo-600 p-3 text-white transition hover:bg-indigo-500 disabled:opacity-40"><Send className="h-4 w-4" /></button></div></form>
        </section>
      </div>
    </div>
  );
}