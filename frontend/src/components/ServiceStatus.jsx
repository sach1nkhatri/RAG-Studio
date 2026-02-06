import React, { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { getBackendHealth, getDbHealth } from '../api/ragService';
import './ServiceStatus.css';

const labels = {
  backend: 'RAG Engine',
  database: 'Bot Database',
  lmStudio: 'LM Studio',
};

function ServiceStatus({ compact = false }) {
  const location = useLocation();
  const [status, setStatus] = useState({ backend: 'loading', database: 'loading', lmStudio: 'loading' });

  useEffect(() => {
    let mounted = true;
    const fetchStatus = async () => {
      try {
        const backendHealth = await getBackendHealth();
        if (mounted) {
          setStatus((prev) => ({ ...prev, backend: 'ok' }));
        }
        try {
          const deepHealth = await getBackendHealth(true);
          if (mounted) {
            setStatus((prev) => ({
              ...prev,
              lmStudio: deepHealth.dependencies?.lmStudio ? 'ok' : 'error',
            }));
          }
        } catch {
          if (mounted) setStatus((prev) => ({ ...prev, lmStudio: 'error' }));
        }
      } catch {
        if (mounted) setStatus((prev) => ({ ...prev, backend: 'error', lmStudio: 'error' }));
      }
      try {
        await getDbHealth();
        if (mounted) setStatus((prev) => ({ ...prev, database: 'ok' }));
      } catch {
        if (mounted) setStatus((prev) => ({ ...prev, database: 'error' }));
      }
    };

    fetchStatus();
    const interval = setInterval(fetchStatus, 30000);
    return () => {
      mounted = false;
      clearInterval(interval);
    };
  }, [location.pathname]);

  return (
    <div className={`service-status${compact ? ' compact' : ''}`}>
      {Object.entries(status).map(([key, value]) => (
        <div key={key} className="service-pill">
          <span className={`icon ${value}`} aria-hidden="true" />
          <div>
            <p>{labels[key]}</p>
            {!compact && <small>{value === 'ok' ? 'Online' : value === 'error' ? 'Unavailable' : 'Checking...'}</small>}
          </div>
        </div>
      ))}
    </div>
  );
}

export default ServiceStatus;

