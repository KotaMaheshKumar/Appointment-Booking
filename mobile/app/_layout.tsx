import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';

import { AuthProvider } from '../src/auth';
import { colors } from '../src/ui';

export default function Layout() {
  return (
    <AuthProvider>
      <StatusBar style="dark" />
      <Stack screenOptions={{ headerTintColor: colors.brand }}>
        <Stack.Screen name="index" options={{ title: 'CityCare Clinic' }} />
        <Stack.Screen name="slots" options={{ title: 'Choose a time' }} />
        <Stack.Screen name="login" options={{ title: 'Log in' }} />
        <Stack.Screen name="register" options={{ title: 'Create account' }} />
        <Stack.Screen name="reset-password" options={{ title: 'Reset password' }} />
        <Stack.Screen name="confirm" options={{ title: 'Confirm booking' }} />
        <Stack.Screen name="appointments" options={{ title: 'My appointments' }} />
      </Stack>
    </AuthProvider>
  );
}
