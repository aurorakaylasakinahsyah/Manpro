const express = require('express');
const router = express.Router();
const analysisController = require('../controllers/analysisController');
const auth = require('../middleware/auth');
const multer = require('multer');
const path = require('path');

// Multer setup for image uploads
const storage = multer.diskStorage({
	destination: (req, file, cb) => {
		cb(null, path.join(__dirname, '../../uploads'));
	},
	filename: (req, file, cb) => {
		const uniqueSuffix = Date.now() + '-' + Math.round(Math.random() * 1e9);
		const ext = path.extname(file.originalname) || '.jpg';
		cb(null, 'fruit-' + uniqueSuffix + ext);
	}
});
const upload = multer({ storage });

// Diabetes analysis endpoints dihapus

/**
 * @route   POST /api/analysis/fruit-vision
 * @desc    Klasifikasi penyakit buah dari gambar (field: image)
 * @access  Private
 */
router.post('/fruit-vision', auth, upload.single('image'), analysisController.analyzeFruitVision);

module.exports = router;
