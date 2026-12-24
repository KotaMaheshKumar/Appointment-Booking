import { router, useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { ActivityIndicator, ScrollView, Text, View } from 'react-native';

import { publicRequest, Slots } from '../src/api';
import { useAuth } from '../src/auth';
import { bookingDates, formatDay, formatTime, hourOf } from '../src/format';
import { Button, colors, ErrorText, Screen, styles } from '../src/ui';

const PARTS = [
  { label: 'Morning', from: 0, to: 12 },
  { label: 'Afternoon', from: 12, to: 17 },
  { label: 'Evening', from: 17, to: 24 },
];

export default function ChooseTime() {
  const { signedIn } = useAuth();
  const [dates] = useState(bookingDates);
  const [day, setDay] = useState(dates[0]);
  const [result, setResult] = useState<Slots | null>(null);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);

  // Reload when the day changes and when the user comes back to this screen.
  useFocusEffect(
    useCallback(() => {
      let current = true; // ignore answers that arrive after a newer request
      setResult(null);
      setError('');
      publicRequest<Slots>(`/slots?date=${day}`)
        .then((data) => current && setResult(data))
        .catch((problem) => current && setError(problem.message));
      return () => {
        current = false;
      };
    }, [day, attempt]),
  );

  function choose(start: string) {
    const pathname = signedIn ? '/confirm' : '/login';
    router.push({ pathname, params: { start } });
  }

  const next = result?.next_available;

  return (
    <Screen>
      <ScrollView horizontal showsHorizontalScrollIndicator={false}>
        <View style={{ flexDirection: 'row', gap: 8 }}>
          {dates.map((date) => (
            <Button
              key={date}
              title={formatDay(date)}
              outline={date !== day}
              onPress={() => setDay(date)}
            />
          ))}
        </View>
      </ScrollView>

      <ErrorText>{error}</ErrorText>
      {error ? (
        <Button title="Try again" onPress={() => setAttempt(attempt + 1)} />
      ) : null}
      {!result && !error ? (
        <ActivityIndicator size="large" color={colors.brand} />
      ) : null}

      {result && result.slots.length === 0 ? (
        <View style={styles.card}>
          <Text style={styles.text}>No free times on this day.</Text>
          {next ? (
            <Button
              title={`Next available: ${formatDay(next)}`}
              onPress={() => setDay(next)}
            />
          ) : null}
        </View>
      ) : null}

      {PARTS.map(({ label, from, to }) => {
        const times = result?.slots.filter(
          (slot) => hourOf(slot) >= from && hourOf(slot) < to,
        );
        if (!times?.length) return null;
        return (
          <View key={label} style={{ gap: 8 }}>
            <Text style={styles.muted}>{label}</Text>
            <View style={styles.row}>
              {times.map((slot) => (
                <Button
                  outline
                  key={slot}
                  title={formatTime(slot)}
                  onPress={() => choose(slot)}
                />
              ))}
            </View>
          </View>
        );
      })}
    </Screen>
  );
}
