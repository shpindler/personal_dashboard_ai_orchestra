import React, { useState } from 'react';
import { Send, Loader2 } from 'lucide-react';
import { sendIdeaToCriticStream } from '../../services/api';
import styles from './CriticWidget.module.css';

const CriticWidget: React.FC = () => {
  const [idea, setIdea] = useState('');
  const [answer, setAnswer] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (idea.trim()) {
      sendIdeaToCriticStream(
        idea,
        (chunk) => {
          setLoading(true);
          setAnswer((answer) => answer += chunk);
        },
        () => {
          setLoading(false);
        },
        (error: Error) => setError(error.toString())
      );
      setIdea('');
    }
  };

  return (
    <div className={styles.widget}>
      <h2 className={styles.title}>
        <span className={styles.icon}>🤔</span>
        Агент-критик
      </h2>
      <form onSubmit={handleSubmit} className={styles.form}>
        <textarea
          value={idea}
          onChange={(e) => setIdea(e.target.value)}
          placeholder="Введите вашу идею..."
          className={styles.textarea}
          rows={3}
          disabled={loading}
        />
        <button
          type="submit"
          disabled={loading}
          className={styles.button}
        >
          {loading ? (
            <>
              <Loader2 size={20} className={styles.spinner} />
              <span>Агент думает...</span>
            </>
          ) : (
            <>
              <Send size={20} />
              <span>Отправить идею</span>
            </>
          )}
        </button>
      </form>
      {error && (
        <div className={styles.error}>
          {error || 'Ошибка: не удалось обработать идею'}
        </div>
      )}
      {answer}
    </div>
  );
};

export default CriticWidget;