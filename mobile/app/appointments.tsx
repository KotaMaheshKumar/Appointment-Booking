import { router, useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { ActivityIndicator, Alert, Text, View } from 'react-native';

import { ApiError, Appointment, userRequest } from '../src/api';
import { useAuth } from '../src/auth';
import { formatDay, formatTime } from '../src/format';
import { Button, colors, ErrorText, Screen, styles } from '../src/ui';

export default function MyAppointments() {
  const { signOut } = useAuth();
  const [items, setItems] = useState<Appointment[] | null>(null);
  const [error, setError] = useState('');
  const [expired, setExpired] = useState(false);

  const load = useCallback(async () => {
    setError('');
    try {
      setItems(await userRequest<Appointment[]>('/appointments'));
      setExpired(false);
    } catch (problem) {
      setError((problem as Error).message);
      if (problem instanceof ApiError && problem.status === 401) {
        setExpired(true);
        await signOut();
      }
    }
    // signOut is recreated on every render, so it is left out on purpose.
  }, []);

  useFocusEffect(
    useCallback(() => {
      load();
    }, [load]),
  );

  async function cancel(id: number) {
    try {
      await userRequest(`/appointments/${id}/cancel`, {});
      await load();
    } catch (problem) {
      setError((problem as Error).message);
    }
  }

  function askToCancel(id: number) {
    Alert.alert('Cancel appointment?', undefined, [
      { text: 'Keep it', style: 'cancel' },
      { text: 'Cancel it', style: 'destructive', onPress: () => cancel(id) },
    ]);
  }

  return (
    <Screen>
      <ErrorText>{error}</ErrorText>
      {expired ? (
        <Button title="Log in" onPress={() => router.push('/login')} />
      ) : null}
      {error && !expired ? <Button title="Try again" onPress={load} /> : null}
      {!items && !error ? (
        <ActivityIndicator size="large" color={colors.brand} />
      ) : null}
      {items?.length === 0 ? (
        <Text style={styles.muted}>You have no upcoming appointments.</Text>
      ) : null}
      {items?.map((item) => (
        <View key={item.id} style={styles.card}>
          <Text style={styles.text}>
            {formatDay(item.start_at)}, {formatTime(item.start_at)}
          </Text>
          {item.can_cancel ? (
            <Button outline title="Cancel" onPress={() => askToCancel(item.id)} />
          ) : (
            <Text style={styles.muted}>Too late to cancel in the app.</Text>
          )}
        </View>
      ))}
      <Button title="Book an appointment" onPress={() => router.push('/slots')} />
    </Screen>
  );
}
