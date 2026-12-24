import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';

import { useAuth } from '../src/auth';
import { Button, ErrorText, Field, Screen } from '../src/ui';

export default function Login() {
  const { start } = useLocalSearchParams<{ start?: string }>();
  const { signIn } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit() {
    setBusy(true);
    setError('');
    try {
      await signIn(email, password);
      if (start) router.replace({ pathname: '/confirm', params: { start } });
      else router.back();
    } catch (problem) {
      setError((problem as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Screen>
      <Field
        label="Email"
        value={email}
        onChangeText={setEmail}
        keyboardType="email-address"
        autoCapitalize="none"
        autoComplete="email"
      />
      <Field
        label="Password"
        value={password}
        onChangeText={setPassword}
        secureTextEntry
        autoCapitalize="none"
        autoComplete="current-password"
      />
      <ErrorText>{error}</ErrorText>
      <Button title="Log in" onPress={submit} disabled={busy} />
      <Button
        outline
        title="Create an account"
        onPress={() =>
          router.replace({
            pathname: '/register',
            params: start ? { start } : {},
          })
        }
      />
      <Button
        outline
        title="Forgot your password?"
        onPress={() => router.push('/reset-password')}
      />
    </Screen>
  );
}
