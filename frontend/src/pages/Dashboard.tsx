// Spidy AI — Dashboard Page
import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  MessageSquare, Brain, FileText, CheckSquare,
  Zap, TrendingUp, Clock, Plus, ArrowRight,
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { chatApi, memoryApi, fileApi, taskApi } from '@/services/api';
import type { ChatListItem, Memory, Document, Task } from '@/types';

interface StatCardProps {
  icon: React.ReactNode;
  label: string;
  value: string | number;
  color: string;
  onClick?: () => void;
}

function StatCard({ icon, label, value, color, onClick }: StatCardProps) {
  return (
    <motion.div
      className="card"
      whileHover={{ y: -2 }}
      onClick={onClick}
      style={{ cursor: onClick ? 'pointer' : 'default' }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', fontWeight: 500, marginBottom: 8 }}>
            {label}
          </p>
          <p style={{ fontSize: '1.75rem', fontWeight: 700, color: 'var(--text-primary)' }}>{value}</p>
        </div>
        <div style={{
          width: 48, height: 48, borderRadius: 12,
          background: color, display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          {icon}
        </div>
      </div>
    </motion.div>
  );
}

function QuickAction({ emoji, label, desc, onClick }: { emoji: string; label: string; desc: string; onClick: () => void }) {
  return (
    <motion.button
      className="card"
      onClick={onClick}
      whileHover={{ scale: 1.02, y: -2 }}
      whileTap={{ scale: 0.98 }}
      style={{
        cursor: 'pointer', textAlign: 'left', width: '100%',
        display: 'flex', alignItems: 'center', gap: 14,
        border: 'none', background: 'var(--bg-secondary)',
      }}
    >
      <span style={{ fontSize: '1.75rem', lineHeight: 1 }}>{emoji}</span>
      <div>
        <div style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--text-primary)' }}>{label}</div>
        <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 2 }}>{desc}</div>
      </div>
      <ArrowRight size={16} style={{ marginLeft: 'auto', color: 'var(--text-muted)' }} />
    </motion.button>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [chats, setChats] = useState<ChatListItem[]>([]);
  const [memories, setMemories] = useState<Memory[]>([]);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      chatApi.list({ limit: 5 }),
      memoryApi.list(),
      fileApi.list({ limit: 5 }),
      taskApi.list({ limit: 5 }),
    ])
      .then(([c, m, d, t]) => {
        setChats(c.data);
        setMemories(m.data);
        setDocuments(d.data);
        setTasks(t.data);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const greeting = () => {
    const h = new Date().getHours();
    if (h < 12) return 'Good morning';
    if (h < 17) return 'Good afternoon';
    return 'Good evening';
  };

  const handleNewChat = async () => {
    try {
      const { data } = await chatApi.create({ title: 'New Conversation' });
      navigate(`/chat/${data.id}`);
    } catch {
      navigate('/chat');
    }
  };

  if (loading) {
    return (
      <div className="page-container">
        <div className="responsive-grid-4" style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 24 }}>
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="skeleton" style={{ height: 100, borderRadius: 12 }} />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="page-container">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -12 }}
        animate={{ opacity: 1, y: 0 }}
        style={{ marginBottom: 28 }}
      >
        <h1 style={{ fontSize: '1.6rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: 4 }}>
          {greeting()}, {user?.name?.split(' ')[0]} 👋
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
          Here's what's happening with your AI workspace
        </p>
      </motion.div>

      {/* Stats Grid */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
        gap: 16,
        marginBottom: 28,
      }}>
        <StatCard
          icon={<MessageSquare size={22} color="white" />}
          label="Total Chats"
          value={chats.length}
          color="linear-gradient(135deg, #7c3aed, #a78bfa)"
          onClick={() => navigate('/chat')}
        />
        <StatCard
          icon={<Brain size={22} color="white" />}
          label="Memories"
          value={memories.length}
          color="linear-gradient(135deg, #059669, #34d399)"
          onClick={() => navigate('/memory')}
        />
        <StatCard
          icon={<FileText size={22} color="white" />}
          label="Documents"
          value={documents.length}
          color="linear-gradient(135deg, #2563eb, #60a5fa)"
          onClick={() => navigate('/documents')}
        />
        <StatCard
          icon={<CheckSquare size={22} color="white" />}
          label="Tasks"
          value={tasks.filter((t) => t.status !== 'done').length}
          color="linear-gradient(135deg, #d97706, #fbbf24)"
          onClick={() => navigate('/tasks')}
        />
      </div>

      <div className="responsive-grid-2" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20 }}>
        {/* Quick Actions */}
        <div>
          <h2 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
            <Zap size={18} color="var(--accent)" /> Quick Actions
          </h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <QuickAction
              emoji="💬"
              label="New Chat"
              desc="Start a conversation with Spidy AI"
              onClick={handleNewChat}
            />
            <QuickAction
              emoji="📝"
              label="Write Proposal"
              desc="Generate an Upwork proposal with AI"
              onClick={() => navigate('/automation')}
            />
            <QuickAction
              emoji="📄"
              label="Upload Document"
              desc="Summarize a PDF or Excel file"
              onClick={() => navigate('/documents')}
            />
            <QuickAction
              emoji="🧠"
              label="Add Memory"
              desc="Save something important to remember"
              onClick={() => navigate('/memory')}
            />
          </div>
        </div>

        {/* Recent Chats */}
        <div>
          <h2 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
            <Clock size={18} color="var(--accent)" /> Recent Chats
          </h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {chats.length === 0 ? (
              <div className="card" style={{ textAlign: 'center', padding: 24, color: 'var(--text-muted)' }}>
                <MessageSquare size={28} style={{ margin: '0 auto 8px', opacity: 0.4 }} />
                <p style={{ fontSize: '0.85rem' }}>No chats yet. Start a conversation!</p>
                <button className="btn-primary" onClick={handleNewChat} style={{ marginTop: 12 }}>
                  <Plus size={16} /> New Chat
                </button>
              </div>
            ) : (
              chats.map((chat) => (
                <motion.div
                  key={chat.id}
                  className="card"
                  whileHover={{ x: 4 }}
                  onClick={() => navigate(`/chat/${chat.id}`)}
                  style={{ cursor: 'pointer', padding: '12px 16px' }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <MessageSquare size={16} color="var(--accent)" style={{ flexShrink: 0 }} />
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <p style={{ fontSize: '0.875rem', fontWeight: 500, color: 'var(--text-primary)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {chat.title}
                      </p>
                      <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                        {new Date(chat.updated_at).toLocaleDateString()}
                      </p>
                    </div>
                    <ArrowRight size={14} color="var(--text-muted)" />
                  </div>
                </motion.div>
              ))
            )}

            {chats.length > 0 && (
              <button className="btn-ghost" onClick={() => navigate('/chat')} style={{ alignSelf: 'flex-start' }}>
                View all chats <ArrowRight size={14} />
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Recent Tasks */}
      {tasks.length > 0 && (
        <div style={{ marginTop: 24 }}>
          <h2 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
            <TrendingUp size={18} color="var(--accent)" /> Active Tasks
          </h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))', gap: 10 }}>
            {tasks.filter((t) => t.status !== 'done').slice(0, 4).map((task) => (
              <div key={task.id} className="card" style={{ padding: '12px 16px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                  <span className={`badge badge-${task.status === 'in_progress' ? 'blue' : 'yellow'}`}>
                    {task.status.replace('_', ' ')}
                  </span>
                </div>
                <p style={{ fontSize: '0.875rem', fontWeight: 500, color: 'var(--text-primary)' }}>
                  {task.title}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
