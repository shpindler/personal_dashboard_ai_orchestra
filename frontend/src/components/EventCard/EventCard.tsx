import React from 'react';
import { Bot, TrendingUp, Newspaper, Sparkles, Clock } from 'lucide-react';
import type { IEvent } from '../../types';
import styles from './EventCard.module.css';

interface EventCardProps {
  event: IEvent;
}

const getAgentIcon = (agentName: string) => {
  switch (agentName) {
    case 'currency': return <TrendingUp size={20} className={styles.iconCurrency} />;
    case 'critic': return <Sparkles size={20} className={styles.iconCritic} />;
    case 'news': return <Newspaper size={20} className={styles.iconNews} />;
    case 'oracle': return <Bot size={20} className={styles.iconOracle} />;
    default: return <Bot size={20} className={styles.iconDefault} />;
  }
};

const getAgentLabel = (agentName: string) => {
  const labels: Record<string, string> = {
    currency: '💱 Валюты',
    critic: '🤔 Критик',
    news: '📰 Новости',
    oracle: '🔮 Оракул',
  };
  return labels[agentName] || agentName;
};

const getAgentColor = (agentName: string) => {
  const colors: Record<string, string> = {
    currency: '#3b82f6',
    critic: '#8b5cf6',
    news: '#22c55e',
    oracle: '#f59e0b',
  };
  return colors[agentName] || '#64748b';
};

// Форматирование payload в зависимости от агента
const formatPayload = (event: IEvent) => {
  if (event.agent_name === 'news') {
    let text = `📰 ${event.payload.title || 'Без заголовка'}\n`;
    text += `📌 ${event.payload.source || 'Неизвестный источник'}\n`;
    
    if (event.payload.ai_summary) {
      text += `\n🤖 AI Summary:\n${event.payload.ai_summary}\n`;
    } else if (event.payload.summary) {
      text += `\n📝 Summary:\n${event.payload.summary}\n`;
    }
    
    if (event.payload.keywords && event.payload.keywords.length > 0) {
      text += `\n🏷️ Keywords: ${event.payload.keywords.join(', ')}`;
    }
    
    if (event.payload.word_count) {
      text += `\n📊 Words: ${event.payload.word_count}`;
    }
    
    if (event.payload.link) {
      text += `\n🔗 ${event.payload.link}`;
    }
    
    return text;
  }
  // Для агента с ответами (answer)
  if (event.agent_name === 'critic') {
    return `💡 Идея: ${event.payload.idea}\n💬 Ответ: ${event.payload.answer}`;
  }
  
  // Для валютного агента
  if (event.agent_name === 'currency' && event.payload.usd_to_rub) {
    return `💵 USD/RUB: ${event.payload.usd_to_rub}\n💶 EUR/RUB: ${event.payload.eur_to_rub}`;
  }
  
  // Для новостного агента
  if (event.agent_name === 'news' && event.payload.title) {
    return `📰 ${event.payload.title}\n${event.payload.summary || ''}`;
  }
  
  return JSON.stringify(event.payload, null, 2);
};

const EventCard: React.FC<EventCardProps> = ({ event }) => {
  const time = new Date(event.created_at).toLocaleTimeString('ru-RU', {
    hour: '2-digit',
    minute: '2-digit',
  });
  
  const date = new Date(event.created_at).toLocaleDateString('ru-RU', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });

  return (
    <div className={styles.card} style={{ borderLeftColor: getAgentColor(event.agent_name) }}>
      <div className={styles.header}>
        <div className={styles.agentInfo}>
          {getAgentIcon(event.agent_name)}
          <span className={styles.agentName}>{getAgentLabel(event.agent_name)}</span>
          <span className={styles.eventId}>#{event.id}</span>
        </div>
        <div className={styles.time}>
          <Clock size={14} />
          <span>{time}</span>
          <span className={styles.date}>{date}</span>
        </div>
      </div>
      <div className={styles.content}>
        <pre>{formatPayload(event)}</pre>
      </div>
    </div>
  );
};

export default EventCard;