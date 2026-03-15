import { createContext, useState, useCallback, type ReactNode } from 'react';

import type { AuthContextValue } from '../types/authTypes';


const AuthContext = createContext<AuthContextValue | null>(null);

interface AuthProviderProps {
    children: ReactNode;
}

function AuthProvider({ children }: AuthProviderProps) {
    // Initialise token
    const [token, setToken] = useState<string | null>(() => localStorage.getItem('token'));

    // Log in, add token to storage
    const signIn = useCallback((newToken: string) => {
        localStorage.setItem('token', newToken);
        setToken(newToken);
    }, []);

    // Log out, remove token from storage
    const signOut = useCallback(() => {
        localStorage.removeItem('token');
        setToken(null);
    }, []);

    const value: AuthContextValue = {
        token,
        isAuthed: !!token,
        signIn,
        signOut,
    };

    return (
        <AuthContext.Provider value={value}>
            {children}
        </AuthContext.Provider>
    )
}

export { AuthContext, AuthProvider };