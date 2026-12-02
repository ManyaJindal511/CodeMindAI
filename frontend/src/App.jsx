import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Navbar from './components/Navbar';
import Footer from './components/Footer';
import LandingPage from './pages/LandingPage';
import ImportPage from './pages/ImportPage';
import DashboardPage from './pages/DashboardPage';
import SearchPage from './pages/SearchPage';
import ChatPage from './pages/ChatPage';

export default function App() {
  return (
    <Router>
      <div className="min-h-screen flex flex-col bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 transition-colors">
        <Navbar />
        <main className="flex-1">
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/import" element={<ImportPage />} />
            <Route path="/repositories/:id" element={<DashboardPage />} />
            <Route path="/repository/:id" element={<DashboardPage />} />
            <Route path="/repositories/:id/search" element={<SearchPage />} />
            <Route path="/repository/:id/chat" element={<ChatPage />} />
          </Routes>
        </main>
        <Footer />
      </div>
    </Router>
  );
}
