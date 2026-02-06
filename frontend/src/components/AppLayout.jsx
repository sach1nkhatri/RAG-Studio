import React, { useEffect, useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { toast } from 'react-toastify';
import { useAuth } from '../context/AuthContext';
import { getBackendHealth, getDbHealth } from '../api/ragService';
import ServiceStatus from './ServiceStatus';
import './AppLayout.css';

const navItems = [
  { to: '/dashboard', label: 'Overview' },
  { to: '/bot-setup', label: 'Bot setup' },
  { to: '/upload', label: 'Upload docs' },
  { to: '/chat', label: 'Chat' },
  { to: '/faq', label: 'FAQ' },
  { to: '/settings', label: 'Settings' },
];

function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [healthBanner, setHealthBanner] = useState(null);

  useEffect(() => {
    const checkHealth = async () => {
      try {
        const backendHealth = await getBackendHealth(true);
        const dbHealth = await getDbHealth();
        const issues = [];
        if (backendHealth.status === 'degraded' || !backendHealth.dependencies?.database) {
          issues.push('Database service');
        }
        if (!backendHealth.dependencies?.lmStudio) {
          issues.push('LM Studio');
        }
        if (issues.length > 0) {
          setHealthBanner(`Warning: ${issues.join(' and ')} ${issues.length === 1 ? 'is' : 'are'} unavailable`);
        } else {
          setHealthBanner(null);
        }
      } catch {
        setHealthBanner('Warning: Unable to check service health');
      }
    };
    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <div className="app-shell">
      <aside className="app-sidebar">
        <div>
          <div className="brand">
            <span>RAG Studio</span>
            <small>Document AI Assistant</small>
          </div>
          <nav>
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>
        <div className="sidebar-footer">
          <div className="user-info">
            <span className="user-name">{user?.name || user?.email || 'User'}</span>
          </div>
          <ServiceStatus />
          <button className="btn ghost small" onClick={handleLogout}>
            Sign out
          </button>
        </div>
      </aside>
      <main className="app-main">
        {healthBanner && (
          <div className="health-banner">
            <span>⚠️ {healthBanner}</span>
          </div>
        )}
        <Outlet />
      </main>
    </div>
  );
}

export default AppLayout;

