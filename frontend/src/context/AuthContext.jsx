import React, { createContext, useContext, useState, useEffect } from 'react';
import { dbClient, backendClient } from '../api/client';
import { toast } from 'react-toastify';

const AuthContext = createContext();

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('token');
    const savedUser = localStorage.getItem('user');
    if (token && savedUser) {
      try {
        const userData = JSON.parse(savedUser);
        setUser(userData);
        // Set Authorization header on both clients
        dbClient.defaults.headers.common['Authorization'] = `Bearer ${token}`;
        backendClient.defaults.headers.common['Authorization'] = `Bearer ${token}`;
        if (userData.theme) {
          document.body.setAttribute('data-theme', userData.theme);
        }
      } catch (_) {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
      }
    }
    setLoading(false);
  }, []);

  const login = async (email, password) => {
    const res = await dbClient.post('/auth/login', { email, password });
    localStorage.setItem('token', res.data.token);
    localStorage.setItem('user', JSON.stringify(res.data.user));
    // Set Authorization header on both clients
    dbClient.defaults.headers.common['Authorization'] = `Bearer ${res.data.token}`;
    backendClient.defaults.headers.common['Authorization'] = `Bearer ${res.data.token}`;
    setUser(res.data.user);
    if (res.data.user?.theme) {
      document.body.setAttribute('data-theme', res.data.user.theme);
    }
    return res.data;
  };

  const register = async (email, password, name = '') => {
    const res = await dbClient.post('/auth/register', { email, password, name });
    localStorage.setItem('token', res.data.token);
    localStorage.setItem('user', JSON.stringify(res.data.user));
    // Set Authorization header on both clients
    dbClient.defaults.headers.common['Authorization'] = `Bearer ${res.data.token}`;
    backendClient.defaults.headers.common['Authorization'] = `Bearer ${res.data.token}`;
    setUser(res.data.user);
    if (res.data.user?.theme) {
      document.body.setAttribute('data-theme', res.data.user.theme);
    }
    return res.data;
  };

  const logout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    delete dbClient.defaults.headers.common['Authorization'];
    delete backendClient.defaults.headers.common['Authorization'];
    setUser(null);
    toast.info('Signed out');
  };

  const updateUser = async (updates) => {
    try {
      const res = await dbClient.put('/auth/me', updates);
      const updated = res.data;
      localStorage.setItem('user', JSON.stringify(updated));
      setUser(updated);
      // Apply theme globally if updated
      if (updates.theme) {
        document.body.setAttribute('data-theme', updates.theme);
      }
      return updated;
    } catch (err) {
      throw err;
    }
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, updateUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}

