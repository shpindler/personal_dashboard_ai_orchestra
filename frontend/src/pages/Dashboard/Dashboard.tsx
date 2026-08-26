import React from 'react';
import EventFeed from '../../components/EventFeed/EventFeed';
import CriticWidget from '../../components/CriticWidget/CriticWidget';
import styles from './Dashboard.module.css';

const Dashboard: React.FC = () => {
  return (
    <div className={styles.grid}>
      <div className={styles.mainColumn}>
        <h2 className={styles.sectionTitle}>
          <span className={styles.sectionIcon}>📡</span>
          Лента событий
        </h2>
        <EventFeed />
      </div>
      <div className={styles.sidebar}>
        <CriticWidget />
        <div className={styles.agentsStatus}>
          <h3 className={styles.statusTitle}>Статус агентов</h3>
          <div className={styles.statusList}>
            <div className={styles.statusItem}>
              <span>💱 Валюты</span>
              <span className={styles.statusActive}>Активен</span>
            </div>
            <div className={styles.statusItem}>
              <span>🤔 Критик</span>
              <span className={styles.statusActive}>Активен</span>
            </div>
            <div className={styles.statusItem}>
              <span>📰 Новости</span>
              <span className={styles.statusActive}>Активен</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;