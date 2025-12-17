// Frontend Firebase initialization (SDK v10 modular)
// Supports both Vite (VITE_*) and CRA (REACT_APP_*) env conventions.
import { initializeApp } from 'firebase/app';
import { getAuth } from 'firebase/auth';
import { getFirestore } from 'firebase/firestore';
import { getStorage } from 'firebase/storage';

const configFromVite = {
  apiKey: import.meta?.env?.VITE_FIREBASE_API_KEY,
  authDomain: import.meta?.env?.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta?.env?.VITE_FIREBASE_PROJECT_ID,
  storageBucket: import.meta?.env?.VITE_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: import.meta?.env?.VITE_FIREBASE_MESSAGING_SENDER_ID,
  appId: import.meta?.env?.VITE_FIREBASE_APP_ID,
};

const configFromCRA = {
  apiKey: process?.env?.REACT_APP_FIREBASE_API_KEY,
  authDomain: process?.env?.REACT_APP_FIREBASE_AUTH_DOMAIN,
  projectId: process?.env?.REACT_APP_FIREBASE_PROJECT_ID,
  storageBucket: process?.env?.REACT_APP_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: process?.env?.REACT_APP_FIREBASE_MESSAGING_SENDER_ID,
  appId: process?.env?.REACT_APP_FIREBASE_APP_ID,
};

const firebaseConfig = {
  ...configFromCRA,
  ...Object.fromEntries(
    Object.entries(configFromVite).filter(([_, v]) => v !== undefined && v !== null)
  ),
};

// Optional: basic validation so you notice missing keys early
const requiredKeys = ['apiKey', 'authDomain', 'projectId', 'appId'];
for (const k of requiredKeys) {
  if (!firebaseConfig[k]) console.warn(`[WARN] Firebase config key missing: ${k}`);
}

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const db = getFirestore(app);
export const storage = getStorage(app);
export default app;
