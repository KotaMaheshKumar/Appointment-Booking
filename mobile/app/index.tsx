import { router } from 'expo-router';
import { Text, View } from 'react-native';

import { useAuth } from '../src/auth';
import { Button, Screen, styles } from '../src/ui';

export default function Home() {
  const { signedIn, signOut } = useAuth();

  return (
    <Screen>
      <View style={styles.card}>
        <Text style={styles.title}>Book your doctor's appointment</Text>
        <Text style={styles.muted}>
          See free times and cancel up to 2 hours before.
        </Text>
        <Button title="Book appointment" onPress={() => router.push('/slots')} />
      </View>
      {signedIn ? (
        <>
          <Button
            outline
            title="My appointments"
            onPress={() => router.push('/appointments')}
          />
          <Button outline title="Log out" onPress={signOut} />
        </>
      ) : (
        <Button outline title="Log in" onPress={() => router.push('/login')} />
      )}
    </Screen>
  );
}
