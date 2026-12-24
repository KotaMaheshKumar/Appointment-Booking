import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';

import { useAuth } from '../src/auth';
import { Button, ErrorText, Field, Screen } from '../src/ui';

export default function Register() {
  const { start } = useLocalSearchParams<{ start?: string }>();
  const { signUp } = useAuth();
  const [form, setForm] = useState({
    email: '',
    full_name: '',
    phone: '',
    password: '',
  });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const change = (name: keyof typeof form) => (value: string) =>
    setForm((old) => ({ ...old, [name]: value }));

  async function submit() {
    setBusy(true);
    setError('');
    try {
      await signUp(form);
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
        label="Full name"
        value={form.full_name}
        onChangeText={change('full_name')}
        autoComplete="name"
      />
      <Field
        label="Email"
        value={form.email}
        onChangeText={change('email')}
        keyboardType="email-address"
        autoCapitalize="none"
        autoComplete="email"
      />
      <Field
        label="Phone (optional)"
        value={form.phone}
        onChangeText={change('phone')}
        keyboardType="phone-pad"
        autoComplete="tel"
      />
      <Field
        label="Password (8 characters or more)"
        value={form.password}
        onChangeText={change('password')}
        secureTextEntry
        autoCapitalize="none"
        autoComplete="new-password"
      />
      <ErrorText>{error}</ErrorText>
      <Button title="Create account" onPress={submit} disabled={busy} />
    </Screen>
  );
}
