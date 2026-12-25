// Every call to the Django API goes through this file.
import * as SecureStore from 'expo-secure-store';

const BASE_URL = process.env.EXPO_PUBLIC_API_URL;

export type Slots = { date: string; slots: string[]; next_available: string | null };
export type Appointment = { id: number; start_at: string; can_cancel: boolean };
type Tokens = { access: string; refresh: string };

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

// Tokens are kept in the phone's encrypted storage.
export async function loadTokens(): Promise<Tokens | null> {
  const access = await SecureStore.getItemAsync('access');
  const refresh = await SecureStore.getItemAsync('refresh');
  return access && refresh ? { access, refresh } : null;
}

export async function saveTokens({ access, refresh }: Tokens) {
  await SecureStore.setItemAsync('access', access);
  await SecureStore.setItemAsync('refresh', refresh);
}

export async function clearTokens() {
  await SecureStore.deleteItemAsync('access');
  await SecureStore.deleteItemAsync('refresh');
}

async function send(path: string, body?: object, token?: string) {
  if (!BASE_URL) {
    throw new ApiError('Set EXPO_PUBLIC_API_URL in mobile/.env and restart.', 0);
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 70000);
  try {
    return await fetch(`${BASE_URL}${path}`, {
      method: body ? 'POST' : 'GET',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
  } catch {
    throw new ApiError('Cannot reach the clinic. Check your connection.', 0);
  } finally {
    clearTimeout(timer);
  }
}

async function readResponse<T>(response: Response): Promise<T> {
  const data = await response.json().catch(() => null);
  if (response.ok) return data as T;
  // Django sends {detail: "..."} or {field: ["...", "..."]}.
  const message =
    data?.detail ?? (data ? Object.values(data).flat().join('\n') : '');
  throw new ApiError(message || 'Something went wrong.', response.status);
}

export async function publicRequest<T>(path: string, body?: object) {
  return readResponse<T>(await send(path, body));
}

// For logged-in users. An expired access token is renewed once.
export async function userRequest<T>(path: string, body?: object): Promise<T> {
  const tokens = await loadTokens();
  if (!tokens) throw new ApiError('Please log in.', 401);

  let response = await send(path, body, tokens.access);
  if (response.status === 401) {
    const renewed = await send('/auth/token/refresh', { refresh: tokens.refresh });
    if (renewed.status === 401) {
      await clearTokens();
      throw new ApiError('Your session ended. Please log in again.', 401);
    }
    const { access } = await readResponse<{ access: string }>(renewed);
    await saveTokens({ access, refresh: tokens.refresh });
    response = await send(path, body, access);
  }
  return readResponse<T>(response);
}
