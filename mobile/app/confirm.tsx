import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';

import { ApiError, userRequest } from '../src/api';
import { useAuth } from '../src/auth';
import { formatDay, formatTime } from '../src/format';
import { Button, ErrorText, Screen, styles } from '../src/ui';

export default function ConfirmBooking() {
  const { start } = useLocalSearchParams<{ start: string }>();
  const { signOut } = useAuth();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function confirm() {
    setBusy(true);
    setError('');
    try {
      await userRequest('/appointments', { start_at: start });
      router.replace('/appointments');
    } catch (problem) {
      setError((problem as Error).message);
      if (problem instanceof ApiError && problem.status === 401) {
        await signOut();
        router.replace({ pathname: '/login', params: { start } });
      }
    } finally {
      setBusy(false);
    }
  }

  if (!start) return null;

  return (
    <Screen>
      <View style={styles.card}>
        <Text style={styles.title}>
          {formatDay(start)}, {formatTime(start)}
        </Text>
        <Text style={styles.muted}>30-minute appointment</Text>
        <Button title="Confirm" onPress={confirm} disabled={busy} />
      </View>
      <ErrorText>{error}</ErrorText>
      <Button outline title="Choose another time" onPress={() => router.back()} />
    </Screen>
  );
}
