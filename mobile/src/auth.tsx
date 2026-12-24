// Remembers whether the user is logged in and shares it with every screen.
import { createContext, ReactNode, useContext, useEffect, useState } from 'react';

import { clearTokens, loadTokens, publicRequest, saveTokens } from './api';

type NewAccount = {
  email: string;
  full_name: string;
  phone: string;
  password: string;
};

type Auth = {
  signedIn: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (account: NewAccount) => Promise<void>;
  signOut: () => Promise<void>;
};

const AuthContext = createContext<Auth | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [signedIn, setSignedIn] = useState(false);

  useEffect(() => {
    loadTokens().then((tokens) => setSignedIn(tokens !== null));
  }, []);

  async function signIn(email: string, password: string) {
    const body = { email: email.trim(), password };
    await saveTokens(await publicRequest('/auth/token', body));
    setSignedIn(true);
  }

  async function signUp(account: NewAccount) {
    await publicRequest('/auth/register', account);
    await signIn(account.email, account.password);
  }

  async function signOut() {
    await clearTokens();
    setSignedIn(false);
  }

  return (
    <AuthContext.Provider value={{ signedIn, signIn, signUp, signOut }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error('useAuth must be used inside AuthProvider');
  return auth;
}
