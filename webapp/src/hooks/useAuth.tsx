import { useContext } from 'react';

import { AuthContext } from '../components/AuthProvider';
import type { AuthContextValue } from '../types/authTypes';


export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
}