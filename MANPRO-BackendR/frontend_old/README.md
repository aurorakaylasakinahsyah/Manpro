# Frontend Firebase Init

This is a minimal Firebase initialization for a React frontend using SDK v10 (modular).

## Environment variables

Use one of the following conventions:

- Vite: create a `.env` file with:
```
VITE_FIREBASE_API_KEY=...
VITE_FIREBASE_AUTH_DOMAIN=...
VITE_FIREBASE_PROJECT_ID=...
VITE_FIREBASE_STORAGE_BUCKET=...
VITE_FIREBASE_MESSAGING_SENDER_ID=...
VITE_FIREBASE_APP_ID=...
```

- CRA (Create React App): create a `.env` file with:
```
REACT_APP_FIREBASE_API_KEY=...
REACT_APP_FIREBASE_AUTH_DOMAIN=...
REACT_APP_FIREBASE_PROJECT_ID=...
REACT_APP_FIREBASE_STORAGE_BUCKET=...
REACT_APP_FIREBASE_MESSAGING_SENDER_ID=...
REACT_APP_FIREBASE_APP_ID=...
```

## Usage in React

```jsx
// src/main.jsx or src/index.jsx
import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App.jsx';
import './firebase'; // initializes Firebase once

ReactDOM.createRoot(document.getElementById('root')).render(<App />);
```

```jsx
// Example in a component (Auth)
import { useEffect, useState } from 'react';
import { auth } from './firebase';
import { onAuthStateChanged, signInWithEmailAndPassword, signOut } from 'firebase/auth';

export default function AuthExample() {
  const [user, setUser] = useState(null);

  useEffect(() => {
    const unsub = onAuthStateChanged(auth, setUser);
    return () => unsub();
  }, []);

  return (
    <div>
      <p>User: {user ? user.email : 'none'}</p>
      <button onClick={() => signInWithEmailAndPassword(auth, 'test@example.com', 'password')}>Sign In</button>
      <button onClick={() => signOut(auth)}>Sign Out</button>
    </div>
  );
}
```

```jsx
// Example Firestore usage
import { db } from './firebase';
import { collection, addDoc, getDocs } from 'firebase/firestore';

async function addSample() {
  await addDoc(collection(db, 'samples'), { createdAt: Date.now() });
}

async function listSamples() {
  const snap = await getDocs(collection(db, 'samples'));
  return snap.docs.map(d => ({ id: d.id, ...d.data() }));
}
```

## Installation (frontend)

Create your React app (Vite recommended) and install deps:

```powershell
npm create vite@latest client -- --template react
cd client
npm install firebase framer-motion react-hot-toast react-icons react-router-dom
```

Then copy `frontend/src/firebase.js` into your client `src/` and set your `.env`.
