import axios from 'axios';
import type { ICriticResponse, IEvent } from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

// Интерцептор для обработки ошибок
api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error.response?.data || error.message);
    return Promise.reject(error);
  }
);

export const getLatestEvents = async (limit: number = 20) => {
  const response = await api.get(`/api/events/latest?limit=${limit}`);
  return response.data as IEvent[];
};

// ... существующие импорты

// Отправить идею критику (с поддержкой стриминга)
export const sendIdeaToCritic = async (idea: string): Promise<ICriticResponse> => {
  const response = await api.post('/api/agent/critic', { idea });
  return response.data;
};

// Стриминг для агента-критика (если бэкенд поддерживает)
export const sendIdeaToCriticStream = async (
  idea: string,
  onChunk: (chunk: string) => void,
  onComplete: (data: any) => void,
  onError: (error: Error) => void
) => {
  try {
    const response = await fetch(`${API_BASE_URL}/api/agent/critic`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ idea }),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const reader = response.body?.getReader();
    const decoder = new TextDecoder();

    if (!reader) {
      throw new Error('No response body');
    }

    let buffer = '';
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6);
          if (data === '[DONE]') {
            onComplete(null);
            return;
          }
          try {
            const parsed = JSON.parse(data);
            if (parsed.chunk) {
              onChunk(parsed.chunk);
            } else if (parsed.done) {
              onComplete(parsed.data);
              return;
            }
          } catch {
            // Если не JSON, передаем как текст
            onChunk(data);
          }
        }
      }
    }
  } catch (error) {
    onError(error as Error);
  }
};

export default api;