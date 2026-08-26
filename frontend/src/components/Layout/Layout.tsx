import React from 'react';
import { Activity } from 'lucide-react';
import styles from './Layout.module.css';

interface LayoutProps {
  children: React.ReactNode;
}

const Layout: React.FC<LayoutProps> = ({ children }) => {
  return (
    <div className={styles.container}>
      <header className={styles.header}>
        <div className={styles.headerContent}>
          <div className={styles.logo}>
            <Activity size={32} className={styles.logoIcon} />
            <h1>AI Orchestra</h1>
            <span className={styles.badge}>Dashboard</span>
          </div>
          <div className={styles.status}>
            <span className={styles.statusDot}></span>
            <span className={styles.statusText}>Online</span>
          </div>
        </div>
      </header>
      <main className={styles.main}>
        {children}
      </main>
    </div>
  );
};

export default Layout;