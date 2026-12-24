import { useState } from 'react';
import { Text } from 'react-native';

import { publicRequest } from '../src/api';
import { Button, ErrorText, Field, Screen, styles } from '../src/ui';

export default function ResetPassword() {
  const [email, setEmail] = useState('');
  const [sent, setSent] = useState(false);
  const [error, setError] = useState('');

  async function submit() {
    setError('');
    try {
      await publicRequest('/auth/password-reset', { email: email.trim() });
      setSent(true);
    } catch (problem) {
      setError((problem as Error).message);
    }
  }

  if (sent) {
    return (
      <Screen>
        <Text style={styles.text}>
          If an account exists for that address, we have sent a reset link.
        </Text>
      </Screen>
    );
  }

  return (
    <Screen>
      <Field
        label="Email"
        value={email}
        onChangeText={setEmail}
        keyboardType="email-address"
        autoCapitalize="none"
      />
      <ErrorText>{error}</ErrorText>
      <Button title="Send reset link" onPress={submit} />
    </Screen>
  );
}
