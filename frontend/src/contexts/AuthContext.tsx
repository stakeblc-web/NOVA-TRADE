import React, { createContext, useContext, useState, useEffect, ReactNode, useCallback } from 'react';
import api from '@/services/api';

interface User {
  id: string;
  email: string;
  name: string;
  role: 'user' | 'admin';
  subscription_tier: string;
  trial_ends_at: string | null;
  subscription_expires_at: string | null;
  is_active: boolean;
  created_at: string;
  total_profit: number;
  total_trades: number;
  profit_share_percentage: number;
}

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  subscriptionActive: boolean;
  subscriptionMessage: string | null;
  signIn: (email: string, password: string) => Promise<boolean>;
  signUp: (name: string, email: string, password: string) => Promise<boolean>;
  signOut: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType>({} as AuthContextType);

export const useAuth = () => useContext(AuthContext);

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [subscriptionActive, setSubscriptionActive] = useState(true);
  const [subscriptionMessage, setSubscriptionMessage] = useState<string | null>(null);

  const refreshUser = useCallback(async () => {
    try {
      const userData = await api.getMe();
      setUser(userData);
    } catch (error) {
      console.error('Failed to refresh user:', error);
    }
  }, []);

  useEffect(() => {
    const initAuth = async () => {
      const token = api.getToken();
      if (token) {
        try {
          const userData = await api.getMe();
          setUser(userData);
        } catch (error) {
          console.error('Auth init failed:', error);
          api.setToken(null);
        }
      }
      setIsLoading(false);
    };
    initAuth();
  }, []);

  const signIn = async (email: string, password: string): Promise<boolean> => {
    try {
      const response = await api.login({ email, password });
      api.setToken(response.access_token);
      setUser(response.user);
      setSubscriptionActive(response.subscription_active);
      setSubscriptionMessage(response.subscription_message);
      return true;
    } catch (error) {
      console.error('Sign in failed:', error);
      return false;
    }
  };

  const signUp = async (name: string, email: string, password: string): Promise<boolean> => {
    try {
      const response = await api.register({ name, email, password });
      api.setToken(response.access_token);
      setUser(response.user);
      setSubscriptionActive(true);
      return true;
    } catch (error) {
      console.error('Sign up failed:', error);
      return false;
    }
  };

  const signOut = () => {
    api.setToken(null);
    setUser(null);
    setSubscriptionActive(true);
    setSubscriptionMessage(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        isLoading,
        subscriptionActive,
        subscriptionMessage,
        signIn,
        signUp,
        signOut,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};
