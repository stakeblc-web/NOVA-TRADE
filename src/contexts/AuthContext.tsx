import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';

interface User {
  email: string;
  name: string;
  role: 'user' | 'admin';
  terminalConnected: boolean;
}

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  signIn: (email: string, password: string) => boolean;
  signUp: (name: string, email: string, password: string) => boolean;
  signOut: () => void;
  connectTerminal: () => void;
}

const AuthContext = createContext<AuthContextType>({} as AuthContextType);

export const useAuth = () => useContext(AuthContext);

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    const stored = localStorage.getItem('xau_user');
    if (stored) setUser(JSON.parse(stored));
  }, []);

  const persist = (u: User | null) => {
    setUser(u);
    if (u) localStorage.setItem('xau_user', JSON.stringify(u));
    else localStorage.removeItem('xau_user');
  };

  const signIn = (email: string, password: string): boolean => {
    if (!email || !password) return false;
    if (email === 'admin@xaubot.com' && password === 'admin123') {
      persist({ email, name: 'Admin', role: 'admin', terminalConnected: true });
      return true;
    }
    const users = JSON.parse(localStorage.getItem('xau_users') || '[]');
    const found = users.find((u: any) => u.email === email && u.password === password);
    if (found) {
      persist({ email: found.email, name: found.name, role: 'user', terminalConnected: found.terminalConnected || false });
      return true;
    }
    return false;
  };

  const signUp = (name: string, email: string, password: string): boolean => {
    if (!name || !email || !password) return false;
    const users = JSON.parse(localStorage.getItem('xau_users') || '[]');
    if (users.find((u: any) => u.email === email)) return false;
    users.push({ name, email, password, terminalConnected: false });
    localStorage.setItem('xau_users', JSON.stringify(users));
    persist({ email, name, role: 'user', terminalConnected: false });
    return true;
  };

  const signOut = () => persist(null);

  const connectTerminal = () => {
    if (user) {
      const updated = { ...user, terminalConnected: true };
      persist(updated);
      const users = JSON.parse(localStorage.getItem('xau_users') || '[]');
      const idx = users.findIndex((u: any) => u.email === user.email);
      if (idx >= 0) { users[idx].terminalConnected = true; localStorage.setItem('xau_users', JSON.stringify(users)); }
    }
  };

  return (
    <AuthContext.Provider value={{ user, isAuthenticated: !!user, signIn, signUp, signOut, connectTerminal }}>
      {children}
    </AuthContext.Provider>
  );
};
