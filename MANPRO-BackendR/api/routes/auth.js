const express = require('express');
const router = express.Router();
const { register, login, forgotPassword, resetPassword } = require('../controllers/authController');
const { getAuth } = require('../utils/firebase');
const expressAsyncHandler = (fn) => (req,res,next) => Promise.resolve(fn(req,res,next)).catch(next);

router.post('/signup', register);
router.post('/signin', login);
router.post('/forgot-password', forgotPassword);
router.post('/reset-password', resetPassword);

// Simple endpoint to verify Firebase ID token when using Firebase Auth
router.get('/verify', expressAsyncHandler(async (req, res) => {
	const idToken = req.header('Authorization')?.split(' ')[1];
	const useFirebase = String(process.env.USE_FIREBASE_AUTH || '').toLowerCase() === 'true';
	if (!useFirebase) return res.status(400).json({ msg: 'Firebase Auth not enabled' });
	if (!idToken) return res.status(401).json({ msg: 'No token' });
	const auth = getAuth();
	const decoded = await auth.verifyIdToken(idToken);
	res.json({ ok: true, uid: decoded.uid, email: decoded.email, firebase: true });
}));

module.exports = router;