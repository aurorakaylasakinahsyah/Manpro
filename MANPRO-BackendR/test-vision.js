const axios = require('axios');
const fs = require('fs');
const FormData = require('form-data');

const BASE = process.env.BASE_URL || 'http://127.0.0.1:7000';
const EMAIL = process.env.TEST_EMAIL || 'tester@example.com';
const PASSWORD = process.env.TEST_PASSWORD || 'password123';
const USE_FIREBASE_AUTH = String(process.env.USE_FIREBASE_AUTH || '').toLowerCase() === 'true';
const DEV_ALLOW_NO_AUTH = String(process.env.DEV_ALLOW_NO_AUTH || '').toLowerCase() === 'true';
const FIREBASE_WEB_API_KEY = process.env.FIREBASE_WEB_API_KEY; // Frontend Web API key

async function getToken() {
  const existing = process.env.TEST_AUTH_TOKEN;
  if (existing) return existing;

  if (USE_FIREBASE_AUTH && FIREBASE_WEB_API_KEY) {
    // Obtain Firebase ID token via REST API
    const signInUrl = `https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=${FIREBASE_WEB_API_KEY}`;
    const signUpUrl = `https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=${FIREBASE_WEB_API_KEY}`;
    try {
      const { data } = await axios.post(signInUrl, { email: EMAIL, password: PASSWORD, returnSecureToken: true });
      return data.idToken;
    } catch (e) {
      // If user not found, sign up then use returned idToken
      const { data } = await axios.post(signUpUrl, { email: EMAIL, password: PASSWORD, returnSecureToken: true });
      return data.idToken;
    }
  }

  // Fallback to local JWT login endpoints
  try {
    const res = await axios.post(`${BASE}/api/auth/signin`, { email: EMAIL, password: PASSWORD });
    return res.data.token;
  } catch (err) {
    if (err.response && err.response.status === 400) {
      await axios.post(`${BASE}/api/auth/signup`, { email: EMAIL, password: PASSWORD });
      const res2 = await axios.post(`${BASE}/api/auth/signin`, { email: EMAIL, password: PASSWORD });
      return res2.data.token;
    }
    throw err;
  }
}

async function run() {
  const url = `${BASE}/api/analysis/fruit-vision`;
  const imagePath = process.argv[2];
  if (!imagePath || !fs.existsSync(imagePath)) {
    console.error('Usage: node test-vision.js <image_path>');
    process.exit(1);
  }

  const token = DEV_ALLOW_NO_AUTH ? null : await getToken();
  const form = new FormData();
  form.append('image', fs.createReadStream(imagePath));

  try {
    const resp = await axios.post(url, form, {
      headers: {
        ...form.getHeaders(),
        Authorization: token ? `Bearer ${token}` : undefined,
      },
      maxBodyLength: Infinity,
      maxContentLength: Infinity,
    });
    console.log('Response:', JSON.stringify(resp.data, null, 2));
  } catch (err) {
    console.error('Error:', err.response?.data || err.message);
    process.exit(1);
  }
}

run();
