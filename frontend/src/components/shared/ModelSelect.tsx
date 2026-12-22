import { useState } from 'react';

export const AI_MODELS = [
  'qwen2.5-coder:7b',
  'openai/gpt-oss-120b',
  'openai/gpt-oss-20b',
  'llama-3.3-70b-versatile',
  'llama-3.1-8b-instant',
  'gemini-2.5-flash',
  'gemini-2.0-flash',
  'gpt-4o',
  'gpt-4o-mini',
  'gpt-3.5-turbo',
  'gpt-4',
  'llama3.2',
  'llama3.1',
  'mistral',
  'codellama',
] as const;

interface ModelSelectProps {
  value: string;
  onChange: (model: string) => void;
}

/**
 * Reusable model picker supporting preset models plus an inline custom model ID input.
 */
export function ModelSelect({ value, onChange }: ModelSelectProps) {
  const isPreset = (AI_MODELS as readonly string[]).includes(value);
  const [customMode, setCustomMode] = useState(!isPreset && value.length > 0);
  const showCustomInput = customMode || (!isPreset && value.length > 0);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
      <select
        className="input"
        value={showCustomInput ? '__custom__' : value}
        onChange={(e) => {
          const next = e.target.value;
          if (next === '__custom__') {
            setCustomMode(true);
            if (isPreset) onChange('');
          } else {
            setCustomMode(false);
            onChange(next);
          }
        }}
      >
        {AI_MODELS.map((m) => (
          <option key={m} value={m}>{m}</option>
        ))}
        <option value="__custom__">Custom model…</option>
      </select>
      {showCustomInput && (
        <input
          className="input"
          placeholder="Enter model ID (e.g. openai/gpt-oss-120b)"
          value={value}
          onChange={(e) => onChange(e.target.value)}
        />
      )}
    </div>
  );
}
