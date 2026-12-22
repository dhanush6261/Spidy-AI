// Spidy AI — Documents Page
import React, { useEffect, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Upload, FileText, Trash2, Download, X, Loader2, File } from 'lucide-react';
import { fileApi } from '@/services/api';
import { useToast } from '@/contexts/ToastContext';
import type { Document } from '@/types';

const FILE_ICONS: Record<string, string> = {
  pdf: '📄', docx: '📝', xlsx: '📊', csv: '📋', txt: '📃',
};

const STATUS_BADGE: Record<string, string> = {
  pending: 'badge-yellow', processing: 'badge-blue', done: 'badge-green', failed: 'badge-red',
};

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

export default function DocumentsPage() {
  const { showToast } = useToast();
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [selectedDoc, setSelectedDoc] = useState<Document | null>(null);
  const [isDragOver, setIsDragOver] = useState(false);
  const [activeTab, setActiveTab] = useState<'summary' | 'text'>('summary');
  const inputRef = useRef<HTMLInputElement>(null);

  const documentsRef = useRef<Document[]>([]);
  useEffect(() => {
    documentsRef.current = documents;
  }, [documents]);

  const load = () =>
    fileApi.list().then(({ data }) => setDocuments(data)).catch(() => {}).finally(() => setLoading(false));

  useEffect(() => { load(); }, []);

  // Stable poll for any pending/processing documents
  useEffect(() => {
    const checkAndPoll = async () => {
      const activeIds = documentsRef.current
        .filter((d) => d.status === 'pending' || d.status === 'processing')
        .map((d) => d.id);

      if (activeIds.length === 0) return;

      for (const id of activeIds) {
        try {
          const { data: updated } = await fileApi.get(id);
          const existing = documentsRef.current.find((d) => d.id === id);
          if (existing && existing.status !== updated.status) {
            setDocuments((prev) =>
              prev.map((d) => (d.id === updated.id ? updated : d))
            );
            setSelectedDoc((curr) => (curr?.id === updated.id ? updated : curr));
            if (updated.status === 'done') {
              showToast('Document processed successfully!', 'success');
            } else if (updated.status === 'failed') {
              showToast('Document processing failed', 'error');
            }
          }
        } catch (err) {
          console.error('Failed to poll document status:', err);
        }
      }
    };

    const interval = setInterval(checkAndPoll, 2500);
    return () => clearInterval(interval);
  }, [showToast]);

  const handleUpload = async (file: File) => {
    if (uploading) return;
    const MAX_SIZE = 50 * 1024 * 1024;
    if (file.size > MAX_SIZE) { showToast('File too large (max 50 MB)', 'error'); return; }

    setUploading(true);
    try {
      const { data } = await fileApi.upload(file);
      setDocuments((prev) => [data, ...prev]);
      setSelectedDoc(data); // Auto-select uploaded file!
      showToast(`${file.name} uploaded! Processing…`, 'success');
    } catch (err: any) {
      showToast(err?.response?.data?.detail ?? 'Upload failed', 'error');
    } finally { setUploading(false); }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) handleUpload(file);
  };

  const handleDownload = async (doc: Document) => {
    try {
      await fileApi.download(doc.id, doc.original_name);
    } catch {
      showToast('Failed to download document', 'error');
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this document?')) return;
    await fileApi.delete(id);
    setDocuments((prev) => prev.filter((d) => d.id !== id));
    if (selectedDoc?.id === id) setSelectedDoc(null);
    showToast('Document deleted', 'info');
  };

  return (
    <div className="page-container">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: 8 }}>
            <FileText size={24} color="var(--accent)" /> Documents
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: 4 }}>
            Upload and analyze PDFs, Word docs, Excel sheets, CSVs, and text files
          </p>
        </div>
        <button className="btn-primary" onClick={() => inputRef.current?.click()} disabled={uploading}>
          {uploading ? <Loader2 size={16} className="animate-spin" /> : <Upload size={16} />}
          Upload File
        </button>
        <input ref={inputRef} type="file" style={{ display: 'none' }}
          accept=".pdf,.docx,.doc,.xlsx,.xls,.csv,.txt"
          onChange={(e) => { const f = e.target.files?.[0]; if (f) handleUpload(f); e.target.value = ''; }}
        />
      </div>

      {/* Drop Zone */}
      <div
        onDragOver={(e) => { e.preventDefault(); setIsDragOver(true); }}
        onDragLeave={() => setIsDragOver(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        style={{
          border: `2px dashed ${isDragOver ? 'var(--accent)' : 'var(--border)'}`,
          borderRadius: 14, padding: 32, textAlign: 'center', cursor: 'pointer',
          background: isDragOver ? 'var(--accent-light)' : 'transparent',
          marginBottom: 24, transition: 'all 0.2s',
        }}
      >
        <Upload size={28} style={{ margin: '0 auto 8px', color: isDragOver ? 'var(--accent)' : 'var(--text-muted)', display: 'block' }} />
        <p style={{ color: isDragOver ? 'var(--accent)' : 'var(--text-muted)', fontSize: '0.9rem' }}>
          {isDragOver ? 'Drop to upload' : 'Drag & drop files here, or click to browse'}
        </p>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.75rem', marginTop: 4 }}>
          PDF · DOCX · XLSX · CSV · TXT · Max 50 MB
        </p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: selectedDoc ? '1fr 380px' : '1fr', gap: 16 }}>
        {/* Document List */}
        <div>
          {loading ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {[1, 2, 3].map((i) => <div key={i} className="skeleton" style={{ height: 80, borderRadius: 12 }} />)}
            </div>
          ) : documents.length === 0 ? (
            <div style={{ textAlign: 'center', padding: 60, color: 'var(--text-muted)' }}>
              <File size={48} style={{ margin: '0 auto 12px', opacity: 0.3 }} />
              <p>No documents yet. Upload your first file!</p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {documents.map((doc) => (
                <motion.div
                  key={doc.id}
                  className="card"
                  whileHover={{ x: 2 }}
                  style={{ padding: '14px 16px', cursor: 'pointer', border: selectedDoc?.id === doc.id ? '1px solid var(--accent)' : undefined }}
                  onClick={() => setSelectedDoc(doc.id === selectedDoc?.id ? null : doc)}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    <span style={{ fontSize: '1.75rem', lineHeight: 1, flexShrink: 0 }}>{FILE_ICONS[doc.file_type] ?? '📄'}</span>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <p style={{ fontSize: '0.875rem', fontWeight: 500, color: 'var(--text-primary)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {doc.original_name}
                      </p>
                      <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginTop: 4 }}>
                        <span className={`badge ${STATUS_BADGE[doc.status]}`}>{doc.status}</span>
                        <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{formatBytes(doc.file_size)}</span>
                        {doc.page_count && <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{doc.page_count} pages</span>}
                        {doc.word_count && <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{doc.word_count.toLocaleString()} words</span>}
                      </div>
                    </div>
                    <div style={{ display: 'flex', gap: 4 }}>
                      <button
                        type="button"
                        className="btn-ghost"
                        style={{ padding: 6 }}
                        aria-label={`Download ${doc.original_name}`}
                        onClick={(e) => { e.stopPropagation(); handleDownload(doc); }}
                      >
                        <Download size={14} />
                      </button>
                      <button
                        type="button"
                        className="btn-ghost"
                        style={{ padding: 6, color: 'var(--error)' }}
                        aria-label={`Delete ${doc.original_name}`}
                        onClick={(e) => { e.stopPropagation(); handleDelete(doc.id); }}
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </div>

        {/* Document Preview Panel */}
        <AnimatePresence>
          {selectedDoc && (
            <motion.div
              key={selectedDoc.id}
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              className="card"
              style={{ position: 'sticky', top: 24, maxHeight: 'calc(100vh - 120px)', overflowY: 'auto' }}
            >
              {/* Header */}
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14 }}>
                <span style={{ fontSize: '1.5rem' }}>{FILE_ICONS[selectedDoc.file_type] ?? '📄'}</span>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <h3 style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--text-primary)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {selectedDoc.original_name}
                  </h3>
                  <p style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{formatBytes(selectedDoc.file_size)}</p>
                </div>
                <button className="btn-ghost" style={{ padding: 4 }} onClick={() => setSelectedDoc(null)}>
                  <X size={16} />
                </button>
              </div>

              {/* Status Checks */}
              {selectedDoc.status === 'done' ? (
                <div>
                  {/* Tab Selector */}
                  <div style={{ display: 'flex', borderBottom: '1px solid var(--border)', marginBottom: 12 }}>
                    <button
                      onClick={() => setActiveTab('summary')}
                      style={{
                        padding: '6px 12px', fontSize: '0.8rem', fontWeight: 600,
                        background: 'none', border: 'none', cursor: 'pointer',
                        color: activeTab === 'summary' ? 'var(--accent)' : 'var(--text-muted)',
                        borderBottom: activeTab === 'summary' ? '2px solid var(--accent)' : 'none',
                      }}
                    >
                      AI Summary
                    </button>
                    <button
                      onClick={() => setActiveTab('text')}
                      style={{
                        padding: '6px 12px', fontSize: '0.8rem', fontWeight: 600,
                        background: 'none', border: 'none', cursor: 'pointer',
                        color: activeTab === 'text' ? 'var(--accent)' : 'var(--text-muted)',
                        borderBottom: activeTab === 'text' ? '2px solid var(--accent)' : 'none',
                      }}
                    >
                      Extracted Text
                    </button>
                  </div>

                  {/* Tab Content */}
                  {activeTab === 'summary' ? (
                    selectedDoc.summary ? (
                      <p style={{ fontSize: '0.82rem', color: 'var(--text-primary)', lineHeight: 1.65, whiteSpace: 'pre-wrap' }}>
                        {selectedDoc.summary}
                      </p>
                    ) : (
                      <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', fontStyle: 'italic' }}>
                        No AI summary generated for this document.
                      </p>
                    )
                  ) : (
                    selectedDoc.extracted_text ? (
                      <p style={{ fontSize: '0.82rem', color: 'var(--text-primary)', lineHeight: 1.6, whiteSpace: 'pre-wrap', maxHeight: '400px', overflowY: 'auto', background: 'var(--bg-secondary)', padding: 10, borderRadius: 8, fontFamily: 'var(--font-mono)' }}>
                        {selectedDoc.extracted_text}
                      </p>
                    ) : (
                      <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', fontStyle: 'italic' }}>
                        No text could be extracted from this document.
                      </p>
                    )
                  )}
                </div>
              ) : (
                <div style={{ textAlign: 'center', padding: 24, color: 'var(--text-muted)' }}>
                  {selectedDoc.status === 'processing' ? (
                    <>
                      <Loader2 size={24} className="animate-spin" style={{ display: 'block', margin: '0 auto 8px' }} />
                      <p style={{ fontSize: '0.85rem' }}>Processing document…</p>
                    </>
                  ) : selectedDoc.status === 'pending' ? (
                    <>
                      <Loader2 size={24} className="animate-spin" style={{ display: 'block', margin: '0 auto 8px', opacity: 0.5 }} />
                      <p style={{ fontSize: '0.85rem' }}>Waiting to process…</p>
                    </>
                  ) : (
                    <p style={{ fontSize: '0.85rem', color: 'var(--error)' }}>Processing failed. Please check the file format.</p>
                  )}
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
