import React from 'react';
import { Loader2, RefreshCw } from 'lucide-react';
import EventCard from '../EventCard/EventCard';
import styles from './EventFeed.module.css';
import { useEvents } from '../../hooks/useEvents';

const EventFeed: React.FC = () => {
  const { data: events, isLoading, isError, error, refetch, isRefetching } = useEvents();

  if (isLoading) {
    return (
      <div className={styles.loading}>
        <Loader2 size={32} className={styles.spinner} />
        <span>Загрузка событий...</span>
      </div>
    );
  }

  if (isError) {
    return (
      <div className={styles.error}>
        <span>❌</span>
        <p>Не удалось загрузить события</p>
        <button onClick={() => refetch()} className={styles.retryButton}>
          <RefreshCw size={16} />
          Повторить
        </button>
        <details>
          <summary>Детали ошибки</summary>
          <pre>{error?.message || 'Неизвестная ошибка'}</pre>
        </details>
      </div>
    );
  }

  if (!events || events.length === 0) {
    return (
      <div className={styles.empty}>
        <span className={styles.emptyIcon}>🤖</span>
        <p>Пока нет событий. Агенты скоро начнут работу!</p>
        <button onClick={() => refetch()} className={styles.retryButton}>
          <RefreshCw size={16} />
          Обновить
        </button>
      </div>
    );
  }

  return (
    <div className={styles.feed}>
      <div className={styles.feedHeader}>
        <span className={styles.eventCount}>📊 Всего событий: {events.length}</span>
        <button 
          onClick={() => refetch()} 
          className={styles.refreshButton}
          disabled={isRefetching}
        >
          <RefreshCw size={16} className={isRefetching ? styles.spinning : ''} />
          {isRefetching ? 'Обновление...' : 'Обновить'}
        </button>
      </div>
      {events.map((event) => (
        <EventCard key={event.id} event={event} />
      ))}
    </div>
  );
};

export default EventFeed;