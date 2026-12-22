// Spidy AI — Automation Page
// AI-powered document generators: Proposal, Resume, Invoice, Meeting Notes, Email, Blog, LinkedIn
import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Zap, Copy, Check, Download, Loader2 } from 'lucide-react';
import { taskApi } from '@/services/api';
import { useToast } from '@/contexts/ToastContext';
import { MarkdownContent } from '@/components/shared/MarkdownContent';

interface AutomationTool {
  id: string;
  emoji: string;
  label: string;
  description: string;
  fields: { key: string; label: string; type: 'text' | 'textarea'; placeholder: string; required?: boolean }[];
}

const TOOLS: AutomationTool[] = [
  {
    id: 'proposal',
    emoji: '📝',
    label: 'Upwork Proposal',
    description: 'Generate a compelling job proposal for Upwork',
    fields: [
      { key: 'job_title', label: 'Job Title', type: 'text', placeholder: 'Full Stack Developer', required: true },
      { key: 'job_description', label: 'Job Description', type: 'textarea', placeholder: 'Paste the job description here…', required: true },
      { key: 'skills', label: 'Your Skills', type: 'text', placeholder: 'React, Python, FastAPI, PostgreSQL' },
      { key: 'experience', label: 'Your Experience', type: 'textarea', placeholder: '5 years building SaaS products…' },
      { key: 'budget', label: 'Rate/Budget', type: 'text', placeholder: '$50/hr or Fixed $500' },
    ],
  },
  {
    id: 'resume',
    emoji: '👤',
    label: 'Resume Builder',
    description: 'Create a professional resume in Markdown format',
    fields: [
      { key: 'name', label: 'Full Name', type: 'text', placeholder: 'John Doe', required: true },
      { key: 'target_role', label: 'Target Role', type: 'text', placeholder: 'Senior Full Stack Developer', required: true },
      { key: 'experience', label: 'Work Experience', type: 'textarea', placeholder: '2020-2024: Senior Dev at XYZ Corp\n- Built microservices…' },
      { key: 'skills', label: 'Skills', type: 'text', placeholder: 'React, TypeScript, Python, Docker, AWS' },
      { key: 'education', label: 'Education', type: 'text', placeholder: 'B.Tech Computer Science, 2020' },
      { key: 'achievements', label: 'Key Achievements', type: 'textarea', placeholder: 'Reduced API latency by 40%…' },
    ],
  },
  {
    id: 'invoice',
    emoji: '💰',
    label: 'Invoice Generator',
    description: 'Create a professional client invoice',
    fields: [
      { key: 'freelancer_name', label: 'Your Name/Company', type: 'text', placeholder: 'John Doe / JD Solutions', required: true },
      { key: 'client_name', label: 'Client Name', type: 'text', placeholder: 'ABC Corp', required: true },
      { key: 'invoice_number', label: 'Invoice #', type: 'text', placeholder: 'INV-2024-001' },
      { key: 'date', label: 'Invoice Date', type: 'text', placeholder: 'Jan 15, 2024' },
      { key: 'services', label: 'Services Rendered', type: 'textarea', placeholder: 'Web Development - 40hrs @ $50/hr = $2000\nAPI Integration - $500' },
      { key: 'payment_terms', label: 'Payment Terms', type: 'text', placeholder: 'Net 14 days' },
      { key: 'payment_details', label: 'Payment Details', type: 'textarea', placeholder: 'PayPal: email@example.com\nBank: Account details…' },
    ],
  },
  {
    id: 'meeting_notes',
    emoji: '📋',
    label: 'Meeting Notes',
    description: 'Transform raw notes into structured meeting minutes',
    fields: [
      { key: 'title', label: 'Meeting Title', type: 'text', placeholder: 'Q1 Planning Meeting', required: true },
      { key: 'date', label: 'Date', type: 'text', placeholder: 'January 15, 2024' },
      { key: 'attendees', label: 'Attendees', type: 'text', placeholder: 'John, Sarah, Mike, CEO' },
      { key: 'notes', label: 'Raw Notes', type: 'textarea', placeholder: 'Paste your raw meeting notes here…', required: true },
    ],
  },
  {
    id: 'email',
    emoji: '✉️',
    label: 'Email Writer',
    description: 'Write professional emails for any purpose',
    fields: [
      { key: 'recipient', label: 'To', type: 'text', placeholder: 'Client name / role', required: true },
      { key: 'subject', label: 'Subject', type: 'text', placeholder: 'Following up on our meeting', required: true },
      { key: 'context', label: 'Context / Purpose', type: 'textarea', placeholder: 'Following up after a demo, requesting payment, onboarding…', required: true },
      { key: 'tone', label: 'Tone', type: 'text', placeholder: 'professional, friendly, urgent' },
    ],
  },
  {
    id: 'blog',
    emoji: '📰',
    label: 'Blog Writer',
    description: 'Generate SEO-optimized blog articles',
    fields: [
      { key: 'title', label: 'Article Title', type: 'text', placeholder: '10 Ways to Improve Your API Performance', required: true },
      { key: 'topic', label: 'Topic/Niche', type: 'text', placeholder: 'Web Development, Performance', required: true },
      { key: 'audience', label: 'Target Audience', type: 'text', placeholder: 'Junior developers, tech founders' },
      { key: 'tone', label: 'Writing Tone', type: 'text', placeholder: 'informative, conversational' },
      { key: 'key_points', label: 'Key Points to Cover', type: 'textarea', placeholder: 'Caching, database indexing, CDN, lazy loading…' },
      { key: 'word_count', label: 'Word Count Target', type: 'text', placeholder: '800' },
    ],
  },
  {
    id: 'linkedin',
    emoji: '💼',
    label: 'LinkedIn Post',
    description: 'Create engaging LinkedIn content that drives engagement',
    fields: [
      { key: 'topic', label: 'Post Topic', type: 'text', placeholder: 'Lessons learned building a SaaS product', required: true },
      { key: 'industry', label: 'Industry', type: 'text', placeholder: 'Technology, Software, Startups' },
      { key: 'key_message', label: 'Key Message', type: 'textarea', placeholder: 'What is the main insight you want to share?', required: true },
      { key: 'tone', label: 'Tone', type: 'text', placeholder: 'professional, personal, inspirational' },
    ],
  },
];

export default function AutomationPage() {
  const { showToast } = useToast();
  const [activeTool, setActiveTool] = useState<AutomationTool | null>(null);
  const [params, setParams] = useState<Record<string, string>>({});
  const [result, setResult] = useState('');
  const [generatedTaskId, setGeneratedTaskId] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);
  const [exportingDocx, setExportingDocx] = useState(false);
  const [copied, setCopied] = useState(false);

  const handleGenerate = async () => {
    if (!activeTool) return;
    const missing = activeTool.fields.filter((f) => f.required && !params[f.key]?.trim());
    if (missing.length) { showToast(`Please fill: ${missing.map((f) => f.label).join(', ')}`, 'error'); return; }

    setGenerating(true);
    setResult('');
    setGeneratedTaskId(null);
    try {
      const { data } = await taskApi.generate(
        activeTool.id,
        params,
        `${activeTool.label} — ${new Date().toLocaleDateString()}`
      );
      setResult(data.result ?? '');
      setGeneratedTaskId(data.id);
      showToast('Generated successfully!', 'success');
    } catch (err: any) {
      showToast(err?.response?.data?.detail ?? 'Generation failed', 'error');
    } finally { setGenerating(false); }
  };

  const handleCopy = async () => {
    await navigator.clipboard.writeText(result);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
    showToast('Copied to clipboard', 'success');
  };

  const handleDownload = () => {
    const blob = new Blob([result], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${activeTool?.id ?? 'output'}-${Date.now()}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDownloadDocx = async () => {
    if (!generatedTaskId) return;
    setExportingDocx(true);
    try {
      const { data } = await taskApi.exportDocx(generatedTaskId);
      const url = URL.createObjectURL(data);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${activeTool?.id ?? 'document'}-${Date.now()}.docx`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      showToast('Failed to export Word document', 'error');
    } finally {
      setExportingDocx(false);
    }
  };

  return (
    <div className="page-container">
      <div style={{ marginBottom: 24 }}>
        <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: 8 }}>
          <Zap size={24} color="var(--accent)" /> Automation
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: 4 }}>
          AI-powered generators for professional documents and content
        </p>
      </div>

      <div className="split-auto-grid" style={{ display: 'grid', gridTemplateColumns: activeTool ? '280px 1fr' : 'repeat(auto-fill, minmax(200px, 1fr))', gap: 16 }}>
        {/* Tool Grid / Tool List */}
        {!activeTool ? (
          TOOLS.map((tool) => (
            <motion.button
              key={tool.id}
              className="card"
              onClick={() => { setActiveTool(tool); setParams({}); setResult(''); }}
              whileHover={{ y: -3, scale: 1.01 }}
              whileTap={{ scale: 0.98 }}
              style={{ cursor: 'pointer', border: 'none', background: 'var(--bg-secondary)', textAlign: 'left' }}
            >
              <span style={{ fontSize: '2rem', display: 'block', marginBottom: 10 }}>{tool.emoji}</span>
              <h3 style={{ fontSize: '0.95rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 6 }}>{tool.label}</h3>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', lineHeight: 1.5 }}>{tool.description}</p>
            </motion.button>
          ))
        ) : (
          <>
            {/* Tool List (sidebar) */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              {TOOLS.map((tool) => (
                <button
                  key={tool.id}
                  onClick={() => { setActiveTool(tool); setParams({}); setResult(''); }}
                  style={{
                    display: 'flex', alignItems: 'center', gap: 10, padding: '10px 12px',
                    borderRadius: 10, border: 'none', cursor: 'pointer', textAlign: 'left',
                    background: activeTool.id === tool.id ? 'var(--accent-light)' : 'transparent',
                    color: activeTool.id === tool.id ? 'var(--accent)' : 'var(--text-secondary)',
                    fontFamily: 'var(--font-sans)', transition: 'all 0.15s',
                  }}
                >
                  <span style={{ fontSize: '1.2rem' }}>{tool.emoji}</span>
                  <span style={{ fontSize: '0.85rem', fontWeight: activeTool.id === tool.id ? 600 : 400 }}>{tool.label}</span>
                </button>
              ))}
            </div>

            {/* Active Tool Panel */}
            <div className="split-auto-inner" style={{ display: 'grid', gridTemplateColumns: result ? '1fr 1fr' : '1fr', gap: 16 }}>
              {/* Input Form */}
              <div className="card">
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
                  <span style={{ fontSize: '1.5rem' }}>{activeTool.emoji}</span>
                  <h2 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)' }}>{activeTool.label}</h2>
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  {activeTool.fields.map((field) => (
                    <div key={field.key}>
                      <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>
                        {field.label} {field.required && <span style={{ color: 'var(--error)' }}>*</span>}
                      </label>
                      {field.type === 'textarea' ? (
                        <textarea
                          className="textarea"
                          placeholder={field.placeholder}
                          value={params[field.key] ?? ''}
                          onChange={(e) => setParams((p) => ({ ...p, [field.key]: e.target.value }))}
                          style={{ minHeight: 80 }}
                        />
                      ) : (
                        <input
                          className="input"
                          placeholder={field.placeholder}
                          value={params[field.key] ?? ''}
                          onChange={(e) => setParams((p) => ({ ...p, [field.key]: e.target.value }))}
                        />
                      )}
                    </div>
                  ))}
                  <button className="btn-primary" onClick={handleGenerate} disabled={generating} style={{ marginTop: 4, justifyContent: 'center' }}>
                    {generating ? <><Loader2 size={16} className="animate-spin" /> Generating…</> : <><Zap size={16} /> Generate</>}
                  </button>
                </div>
              </div>

              {/* Result */}
              <AnimatePresence>
                {result && (
                  <motion.div
                    className="card"
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0 }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
                      <h3 style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--text-primary)' }}>Generated Output</h3>
                      <div style={{ display: 'flex', gap: 6 }}>
                        <button className="btn-ghost" onClick={handleCopy} style={{ fontSize: '0.75rem' }}>
                          {copied ? <><Check size={14} /> Copied</> : <><Copy size={14} /> Copy</>}
                        </button>
                        <button className="btn-ghost" onClick={handleDownload} style={{ fontSize: '0.75rem' }}>
                          <Download size={14} /> .md
                        </button>
                        {generatedTaskId && (
                          <button
                            className="btn-primary"
                            onClick={handleDownloadDocx}
                            disabled={exportingDocx}
                            style={{ fontSize: '0.75rem', padding: '6px 10px' }}
                          >
                            {exportingDocx ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />}
                            Word (.docx)
                          </button>
                        )}
                      </div>
                    </div>
                    <MarkdownContent
                      content={result}
                      style={{
                        background: 'var(--bg-tertiary)',
                        borderRadius: 10,
                        padding: 16,
                        lineHeight: 1.7,
                        maxHeight: 500,
                        overflowY: 'auto',
                      }}
                    />
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
