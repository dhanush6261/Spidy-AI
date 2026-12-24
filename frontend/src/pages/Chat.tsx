// Spidy AI — Chat Page
// Full-featured chat with streaming, markdown, syntax highlighting, history.
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark, oneLight } from 'react-syntax-highlighter/dist/esm/styles/prism';
import {
  Send, Plus, Copy, Check, Trash2,
  Bot, User, MessageSquare, Loader2, Mic, MicOff,
} from 'lucide-react';
import { chatApi, streamMessage } from '@/services/api';
import { useTheme } from '@/contexts/ThemeContext';
import { useToast } from '@/contexts/ToastContext';
import type { Chat, ChatListItem, Message } from '@/types';

// ── Message Bubble ────────────────────────────────────────────────────────────
function MessageBubble({
  message,
  isStreaming,
  theme,
}: {
  message: Message & { streaming?: boolean };
  isStreaming?: boolean;
  theme: string;
}) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === 'user';

  const copyToClipboard = async () => {
    await navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      style={{
        display: 'flex',
        gap: 12,
        padding: '4px 0',
        flexDirection: isUser ? 'row-reverse' : 'row',
        alignItems: 'flex-start',
      }}
    >
      {/* Avatar */}
      <div className="avatar" style={{
        background: isUser
          ? 'linear-gradient(135deg, var(--accent), #ec4899)'
          : 'linear-gradient(135deg, #059669, #34d399)',
        color: 'white', fontSize: '0.9rem',
      }}>
        {isUser ? <User size={16} /> : <Bot size={16} />}
      </div>

      {/* Bubble */}
      <div style={{ maxWidth: '72%', position: 'relative' }}>
        <div style={{
          padding: '12px 16px',
          borderRadius: isUser ? '16px 4px 16px 16px' : '4px 16px 16px 16px',
          background: isUser ? 'var(--accent)' : 'var(--bg-secondary)',
          color: isUser ? 'white' : 'var(--text-primary)',
          border: isUser ? 'none' : '1px solid var(--border)',
          fontSize: '0.9rem',
          lineHeight: 1.65,
        }}>
          {isUser ? (
            <p style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{message.content}</p>
          ) : (
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                code({ node: _node, className, children, ...props }: any) {
                  const match = /language-(\w+)/.exec(className || '');
                  const isBlock = !props.inline;
                  return isBlock ? (
                    <div className="code-block" style={{ margin: '8px 0' }}>
                      <div style={{
                        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                        padding: '6px 12px',
                        background: theme === 'dark' ? '#1e1e2e' : '#f3f4f6',
                        borderRadius: '8px 8px 0 0',
                        fontSize: '0.75rem', color: 'var(--text-muted)',
                      }}>
                        <span>{match?.[1] ?? 'code'}</span>
                        <button
                          onClick={() => { navigator.clipboard.writeText(String(children)); }}
                          className="btn-ghost"
                          style={{ padding: '2px 6px', fontSize: '0.7rem' }}
                        >
                          <Copy size={12} /> Copy
                        </button>
                      </div>
                      <SyntaxHighlighter
                        style={theme === 'dark' ? oneDark : oneLight}
                        language={match?.[1] ?? 'text'}
                        PreTag="div"
                        customStyle={{ margin: 0, borderRadius: '0 0 8px 8px', fontSize: '0.82rem' }}
                      >
                        {String(children).replace(/\n$/, '')}
                      </SyntaxHighlighter>
                    </div>
                  ) : (
                    <code style={{
                      background: 'var(--bg-tertiary)', padding: '2px 6px',
                      borderRadius: 4, fontFamily: 'var(--font-mono)', fontSize: '0.85em',
                    }}>
                      {children}
                    </code>
                  );
                },
                p: ({ children }) => <p style={{ margin: '4px 0' }}>{children}</p>,
                ul: ({ children }) => <ul style={{ margin: '4px 0', paddingLeft: 20 }}>{children}</ul>,
                ol: ({ children }) => <ol style={{ margin: '4px 0', paddingLeft: 20 }}>{children}</ol>,
                li: ({ children }) => <li style={{ margin: '2px 0' }}>{children}</li>,
                h1: ({ children }) => <h1 style={{ fontSize: '1.2em', fontWeight: 700, margin: '8px 0 4px' }}>{children}</h1>,
                h2: ({ children }) => <h2 style={{ fontSize: '1.1em', fontWeight: 700, margin: '8px 0 4px' }}>{children}</h2>,
                h3: ({ children }) => <h3 style={{ fontSize: '1em', fontWeight: 600, margin: '6px 0 2px' }}>{children}</h3>,
                blockquote: ({ children }) => (
                  <blockquote style={{
                    borderLeft: '3px solid var(--accent)', paddingLeft: 12, margin: '6px 0',
                    color: 'var(--text-secondary)', fontStyle: 'italic',
                  }}>{children}</blockquote>
                ),
              }}
            >
              {message.content}
            </ReactMarkdown>
          )}

          {/* Typing cursor during streaming */}
          {isStreaming && message.streaming && (
            <span className="animate-blink" style={{ color: isUser ? 'white' : 'var(--accent)' }}>▋</span>
          )}
        </div>

        {/* Action bar */}
        {!isUser && !message.streaming && (
          <div style={{ display: 'flex', gap: 4, marginTop: 4 }}>
            <button onClick={copyToClipboard} className="btn-ghost" style={{ padding: '4px 8px', fontSize: '0.75rem' }}>
              {copied ? <><Check size={12} /> Copied</> : <><Copy size={12} /> Copy</>}
            </button>
            {message.model && (
              <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', padding: '4px 8px', alignSelf: 'center' }}>
                {message.model}
              </span>
            )}
          </div>
        )}
      </div>
    </motion.div>
  );
}

// ── Chat Sidebar (conversation list) ─────────────────────────────────────────
function ChatList({
  chats,
  activeChatId,
  mobileOpen,
  onSelect,
  onNew,
  onDelete,
}: {
  chats: ChatListItem[];
  activeChatId?: string;
  mobileOpen?: boolean;
  onSelect: (id: string) => void;
  onNew: () => void;
  onDelete: (id: string) => void;
}) {
  return (
    <div
      className={`chat-list-panel ${mobileOpen ? 'open' : ''}`}
      style={{
        width: 240, borderRight: '1px solid var(--border)',
        display: 'flex', flexDirection: 'column', height: '100%',
        background: 'var(--bg-secondary)',
      }}
    >
      <div style={{ padding: '16px 12px 12px' }}>
        <button className="btn-primary" onClick={onNew} style={{ width: '100%', justifyContent: 'center' }}>
          <Plus size={16} /> New Chat
        </button>
      </div>
      <div style={{ flex: 1, overflowY: 'auto', padding: '0 8px 8px' }}>
        {chats.map((chat) => (
          <div
            key={chat.id}
            style={{
              display: 'flex', alignItems: 'center', gap: 8,
              padding: '8px 10px', borderRadius: 8, marginBottom: 2,
              cursor: 'pointer',
              background: activeChatId === chat.id ? 'var(--accent-light)' : 'transparent',
              color: activeChatId === chat.id ? 'var(--accent)' : 'var(--text-secondary)',
              transition: 'all 0.15s',
            }}
            onClick={() => onSelect(chat.id)}
          >
            <MessageSquare size={14} style={{ flexShrink: 0 }} />
            <span style={{ fontSize: '0.8rem', flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {chat.title}
            </span>
            <button
              onClick={(e) => { e.stopPropagation(); onDelete(chat.id); }}
              className="btn-ghost"
              style={{ padding: 2, opacity: 0.5, flexShrink: 0 }}
            >
              <Trash2 size={12} />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}

// ── Main Chat Page ────────────────────────────────────────────────────────────
export default function ChatPage() {
  const { chatId } = useParams<{ chatId?: string }>();
  const navigate = useNavigate();
  const { theme } = useTheme();
  const { showToast } = useToast();

  const [chats, setChats] = useState<ChatListItem[]>([]);
  const [activeChat, setActiveChat] = useState<Chat | null>(null);
  const [messages, setMessages] = useState<(Message & { streaming?: boolean })[]>([]);
  const [input, setInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [loadingChat, setLoadingChat] = useState(false);
  const [mobileListOpen, setMobileListOpen] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const recognitionRef = useRef<any>(null);

  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Scroll to bottom
  const scrollToBottom = useCallback(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  useEffect(() => { scrollToBottom(); }, [messages, scrollToBottom]);

  // Load chat list
  useEffect(() => {
    chatApi.list({ limit: 50 }).then(({ data }) => setChats(data)).catch(() => {});
  }, []);

  // Load specific chat
  useEffect(() => {
    if (!chatId) { setActiveChat(null); setMessages([]); return; }
    setLoadingChat(true);
    chatApi
      .get(chatId)
      .then(({ data }) => {
        setActiveChat(data);
        setMessages(data.messages);
      })
      .catch(() => showToast('Failed to load chat', 'error'))
      .finally(() => setLoadingChat(false));
  }, [chatId, showToast]);

  const handleNewChat = async () => {
    try {
      const { data } = await chatApi.create({ title: 'New Conversation' });
      setChats((prev) => [data as unknown as ChatListItem, ...prev]);
      navigate(`/chat/${data.id}`);
    } catch (err: any) {
      console.error('Failed to create chat error:', err);
      const msg = err?.response?.data?.detail ?? err?.message ?? 'Failed to create chat';
      showToast(msg, 'error');
    }
  };

  const handleDeleteChat = async (id: string) => {
    try {
      await chatApi.delete(id);
      setChats((prev) => prev.filter((c) => c.id !== id));
      if (chatId === id) navigate('/chat');
      showToast('Chat deleted', 'info');
    } catch { showToast('Failed to delete', 'error'); }
  };

  const handleSend = async () => {
    const content = input.trim();
    if (!content || isStreaming || !chatId) return;

    const userMsg: Message = {
      id: `tmp-${Date.now()}`,
      chat_id: chatId,
      role: 'user',
      content,
      tokens: 0,
      model: null,
      is_error: false,
      created_at: new Date().toISOString(),
    };

    const assistantMsg: Message & { streaming: boolean } = {
      id: `stream-${Date.now()}`,
      chat_id: chatId,
      role: 'assistant',
      content: '',
      tokens: 0,
      model: null,
      is_error: false,
      created_at: new Date().toISOString(),
      streaming: true,
    };

    setMessages((prev) => [...prev, userMsg, assistantMsg]);
    setInput('');
    setIsStreaming(true);

    let receivedAnyChunk = false;
    try {
      await streamMessage(chatId, content, undefined, (chunk) => {
        receivedAnyChunk = true;
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsg.id ? { ...m, content: m.content + chunk } : m
          )
        );
      });
    } catch (err) {
      console.error('Stream error:', err);
      if (!receivedAnyChunk) {
        setInput((curr) => (curr ? curr : content));
      }
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantMsg.id
            ? { ...m, content: '⚠️ Failed to get response. Your draft has been preserved.', is_error: true }
            : m
        )
      );
    } finally {
      setMessages((prev) =>
        prev.map((m) => m.id === assistantMsg.id ? { ...m, streaming: false } : m)
      );
      setIsStreaming(false);
      // Update chat title in sidebar & active header
      chatApi.list({ limit: 50 }).then(({ data }) => {
        setChats(data);
        const updated = data.find((c) => c.id === chatId);
        if (updated) {
          setActiveChat((prev) => (prev ? { ...prev, title: updated.title } : prev));
        }
      }).catch(() => {});
    }
  };

  const toggleVoiceInput = () => {
    if (isListening && recognitionRef.current) {
      recognitionRef.current.stop();
      setIsListening(false);
      return;
    }

    const SpeechRecognitionCtor =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognitionCtor) {
      showToast('Voice typing is not supported in this browser. Try Chrome or Edge.', 'error');
      return;
    }

    const recognition = new SpeechRecognitionCtor();
    recognition.lang = 'en-US';
    recognition.interimResults = true;
    recognition.continuous = false;

    const baseInput = input.trim();
    recognition.onresult = (event: any) => {
      let transcript = '';
      for (let i = 0; i < event.results.length; i += 1) {
        transcript += event.results[i][0].transcript;
      }
      const nextText = baseInput ? `${baseInput} ${transcript.trim()}` : transcript.trim();
      setInput(nextText);
    };
    recognition.onerror = () => {
      setIsListening(false);
      showToast('Microphone permission denied or unavailable', 'error');
    };
    recognition.onend = () => {
      setIsListening(false);
    };

    recognitionRef.current = recognition;
    setIsListening(true);
    recognition.start();
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Auto-resize textarea
  const handleInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    e.target.style.height = 'auto';
    e.target.style.height = `${Math.min(e.target.scrollHeight, 160)}px`;
  };

  return (
    <div className="chat-shell" style={{ display: 'flex', height: '100vh', overflow: 'hidden' }}>
      {mobileListOpen && (
        <div
          className="mobile-backdrop"
          style={{ zIndex: 75 }}
          onClick={() => setMobileListOpen(false)}
        />
      )}
      {/* Chat List Sidebar */}
      <ChatList
        chats={chats}
        activeChatId={chatId}
        mobileOpen={mobileListOpen}
        onSelect={(id) => {
          setMobileListOpen(false);
          navigate(`/chat/${id}`);
        }}
        onNew={() => {
          setMobileListOpen(false);
          handleNewChat();
        }}
        onDelete={handleDeleteChat}
      />

      {/* Main Chat Area */}
      <div style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        {/* Header */}
        <div style={{
          padding: '12px 16px',
          borderBottom: '1px solid var(--border)',
          display: 'flex',
          alignItems: 'center',
          gap: 10,
          background: 'var(--bg-primary)',
        }}>
          <button
            type="button"
            className="btn-ghost mobile-chat-btn"
            style={{ padding: '6px 8px', fontSize: '0.78rem' }}
            onClick={() => setMobileListOpen((v) => !v)}
            aria-label="Toggle conversations"
          >
            <MessageSquare size={16} /> Chats
          </button>
          <div className="avatar" style={{ background: 'linear-gradient(135deg, var(--accent), #ec4899)', color: 'white' }}>
            <Bot size={18} />
          </div>
          <div>
            <div style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--text-primary)' }}>
              {activeChat?.title ?? 'Spidy AI'}
            </div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              {isStreaming ? '● Thinking…' : 'Online'}
            </div>
          </div>
          {activeChat && (
            <span style={{ marginLeft: 'auto', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              {messages.length} messages
            </span>
          )}
        </div>

        {/* Messages Area */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '20px' }}>
          {!chatId ? (
            // Empty state — no chat selected
            <div style={{
              height: '100%', display: 'flex', flexDirection: 'column',
              alignItems: 'center', justifyContent: 'center', gap: 16,
            }}>
              <div style={{
                width: 72, height: 72, borderRadius: 18,
                background: 'linear-gradient(135deg, var(--accent), #ec4899)',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                boxShadow: 'var(--accent-glow)',
              }}>
                <Bot size={36} color="white" />
              </div>
              <div style={{ textAlign: 'center' }}>
                <h2 style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: 8 }}>
                  How can I help you today?
                </h2>
                <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', maxWidth: 360 }}>
                  Start a new conversation, or select a previous chat from the sidebar.
                </p>
              </div>
              <button className="btn-primary" onClick={handleNewChat}>
                <Plus size={18} /> Start New Chat
              </button>
            </div>
          ) : loadingChat ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              {[1, 2, 3].map((i) => (
                <div key={i} className="skeleton" style={{ height: 60, borderRadius: 12 }} />
              ))}
            </div>
          ) : messages.length === 0 ? (
            <div style={{
              height: '100%', display: 'flex', flexDirection: 'column',
              alignItems: 'center', justifyContent: 'center', gap: 12,
            }}>
              <Bot size={40} color="var(--text-muted)" />
              <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>
                Send a message to start the conversation
              </p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxWidth: 860, margin: '0 auto' }}>
              <AnimatePresence>
                {messages.map((msg) => (
                  <MessageBubble
                    key={msg.id}
                    message={msg}
                    isStreaming={isStreaming}
                    theme={theme}
                  />
                ))}
              </AnimatePresence>
              <div ref={bottomRef} />
            </div>
          )}
        </div>

        {/* Input Area */}
        {chatId && (
          <div style={{
            padding: '16px 20px',
            borderTop: '1px solid var(--border)',
            background: 'var(--bg-primary)',
          }}>
            <div style={{
              maxWidth: 860, margin: '0 auto',
              display: 'flex', gap: 12, alignItems: 'flex-end',
              background: 'var(--bg-secondary)',
              border: '1px solid var(--border)',
              borderRadius: 14,
              padding: '8px 8px 8px 16px',
              transition: 'border-color 0.2s',
            }}
            onFocus={() => {}}
            >
              <textarea
                ref={inputRef}
                value={input}
                onChange={handleInput}
                onKeyDown={handleKeyDown}
                placeholder="Message Spidy AI… (Enter to send, Shift+Enter for new line)"
                disabled={isStreaming}
                id="chat-input"
                style={{
                  flex: 1, border: 'none', outline: 'none',
                  background: 'transparent', color: 'var(--text-primary)',
                  fontSize: '0.9rem', fontFamily: 'var(--font-sans)',
                  resize: 'none', minHeight: 24, maxHeight: 160,
                  lineHeight: 1.6, padding: '4px 0',
                }}
                rows={1}
              />
              <button
                type="button"
                onClick={toggleVoiceInput}
                disabled={isStreaming}
                id="chat-mic"
                title={isListening ? 'Stop voice typing' : 'Voice to text'}
                aria-label={isListening ? 'Stop voice typing' : 'Voice to text'}
                style={{
                  width: 38, height: 38, borderRadius: 10, border: 'none',
                  background: isListening ? 'rgba(239, 68, 68, 0.16)' : 'var(--bg-tertiary)',
                  color: isListening ? '#ef4444' : 'var(--text-secondary)',
                  cursor: isStreaming ? 'not-allowed' : 'pointer',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  flexShrink: 0, transition: 'all 0.15s',
                }}
              >
                {isListening ? <MicOff size={18} /> : <Mic size={18} />}
              </button>
              <button
                onClick={handleSend}
                disabled={!input.trim() || isStreaming}
                id="chat-send"
                style={{
                  width: 38, height: 38, borderRadius: 10, border: 'none',
                  background: input.trim() && !isStreaming ? 'var(--accent)' : 'var(--bg-tertiary)',
                  color: input.trim() && !isStreaming ? 'white' : 'var(--text-muted)',
                  cursor: input.trim() && !isStreaming ? 'pointer' : 'not-allowed',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  flexShrink: 0, transition: 'all 0.15s',
                }}
              >
                {isStreaming ? <Loader2 size={18} className="animate-spin" /> : <Send size={18} />}
              </button>
            </div>
            <p style={{ textAlign: 'center', fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: 8 }}>
              Spidy AI can make mistakes. Verify important information.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
