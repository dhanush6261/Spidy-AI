import type { CSSProperties } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface MarkdownContentProps {
  content: string;
  style?: CSSProperties;
}

/**
 * Shared GFM Markdown renderer for AI-generated summaries, proposals, and task results.
 */
export function MarkdownContent({ content, style }: MarkdownContentProps) {
  return (
    <div
      className="markdown-body"
      style={{
        fontSize: '0.82rem',
        lineHeight: 1.65,
        color: 'var(--text-primary)',
        overflowX: 'auto',
        ...style,
      }}
    >
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
    </div>
  );
}
