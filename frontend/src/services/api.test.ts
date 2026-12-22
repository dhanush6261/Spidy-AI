import { beforeEach, describe, expect, it, vi } from 'vitest';
import axios from 'axios';
import { streamMessage } from './api';

function makeLocalStorageMock() {
  const store = new Map<string, string>();
  return {
    getItem: (k: string) => store.get(k) ?? null,
    setItem: (k: string, v: string) => store.set(k, v),
    removeItem: (k: string) => store.delete(k),
    clear: () => store.clear(),
  };
}

function makeByteChunkedStream(payload: string, chunkSize: number): ReadableStream<Uint8Array> {
  const encoded = new TextEncoder().encode(payload);
  let offset = 0;
  return new ReadableStream<Uint8Array>({
    pull(controller) {
      if (offset >= encoded.length) {
        controller.close();
        return;
      }
      controller.enqueue(encoded.slice(offset, offset + chunkSize));
      offset += chunkSize;
    },
  });
}

describe('streamMessage SSE parser & auth refresh', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    const ls = makeLocalStorageMock();
    ls.setItem('access_token', 'old-access');
    ls.setItem('refresh_token', 'valid-refresh');
    vi.stubGlobal('localStorage', ls);
    vi.stubGlobal('window', { location: { pathname: '/chat', href: '' } });
  });

  it('reconstructs multiline code blocks, Telugu text, and emojis split across 1-byte boundaries', async () => {
    const expected = '```python\ndef hi():\n    print("నమస్కారం 🕷️")\n\nreturn True\n```';
    const events = [
      `data: ${JSON.stringify({ delta: '```python\ndef hi():\n' })}\n\n`,
      `data: ${JSON.stringify({ delta: '    print("నమస్కారం 🕷️")\n\n' })}\n\n`,
      `data: ${JSON.stringify({ delta: 'return True\n```' })}\n\n`,
      'data: [DONE]\n\n',
    ].join('');

    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(makeByteChunkedStream(events, 1), {
          status: 200,
          headers: { 'Content-Type': 'text/event-stream' },
        })
      )
    );

    const chunks: string[] = [];
    const result = await streamMessage('chat-1', 'hello', undefined, (c) => chunks.push(c));
    expect(result).toBe(expected);
    expect(chunks.join('')).toBe(expected);
  });

  it('handles multiple SSE events delivered in a single read', async () => {
    const events = [
      `data: ${JSON.stringify({ delta: 'Part A ' })}\n\n`,
      `data: ${JSON.stringify({ delta: 'Part B' })}\n\n`,
      'data: [DONE]\n\n',
    ].join('');

    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(makeByteChunkedStream(events, events.length), { status: 200 })
      )
    );

    const result = await streamMessage('chat-1', 'hello');
    expect(result).toBe('Part A Part B');
  });

  it('refreshes expired access token once and retries streamMessage on 401', async () => {
    const events = `data: ${JSON.stringify({ delta: 'Recovered!' })}\n\ndata: [DONE]\n\n`;
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response(null, { status: 401 }))
      .mockResolvedValueOnce(new Response(makeByteChunkedStream(events, 64), { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);

    const postSpy = vi.spyOn(axios, 'post').mockResolvedValue({
      data: {
        access_token: 'new-access',
        refresh_token: 'new-refresh',
        token_type: 'bearer',
        user: { id: 'u1' },
      },
    } as any);

    const result = await streamMessage('chat-1', 'retry me');
    expect(result).toBe('Recovered!');
    expect(postSpy).toHaveBeenCalledTimes(1);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(localStorage.getItem('access_token')).toBe('new-access');
  });

  it('clears tokens and rejects cleanly when refresh fails', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(null, { status: 401 }));
    vi.stubGlobal('fetch', fetchMock);
    vi.spyOn(axios, 'post').mockRejectedValue(new Error('Refresh invalid'));

    await expect(streamMessage('chat-1', 'fail me')).rejects.toThrow('Refresh invalid');
    expect(localStorage.getItem('access_token')).toBeNull();
    expect(localStorage.getItem('refresh_token')).toBeNull();
  });
});
