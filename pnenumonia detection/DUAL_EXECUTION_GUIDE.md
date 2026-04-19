# Pneumonia Detection - Dual Execution Modes

Your pneumonia detection system now supports **two execution modes**:

## 🚀 Quick Start

### Option 1: INTERACTIVE LAUNCHER (Recommended)
```bash
python launcher.py
```
A menu will appear where you can choose between Terminal or Website mode.

---

## 📱 Mode 1: TERMINAL MODE (CLI)

**Best for:** Single image analysis from command line

### Run Single Image Analysis:
```bash
python cli_analysis.py actual_normal_xray.jpg
```

### Save Results to CSV:
```bash
python cli_analysis.py actual_normal_xray.jpg -o results.csv
```

### Output Example:
```
============================================================
PNEUMONIA DETECTION - TERMINAL MODE
============================================================
Image: actual_normal_xray.jpg
Time: 2026-04-18 11:36:00
------------------------------------------------------------

RESULTS:
  Risk Level:     LOW (Normal)
  Accuracy:       92.5%

METRICS:
  MSE Score:      0.001234
  SSIM Score:     0.856300
  Hybrid Score:   0.234567

ERROR STATISTICS:
  Mean Error:     0.015600
  Std Deviation:  0.024500
  Max Error:      0.089200

INTERPRETATION:
  Lungs appear normal with typical patterns...
============================================================
```

### Command-Line Arguments:
```
-h, --help          Show help message
-o, --output FILE   Save results to CSV file
```

---

## 🌐 Mode 2: WEBSITE MODE (Streamlit)

**Best for:** Batch analysis, historical tracking, professional interface

### Start Web Server:
```bash
python launcher.py
# Select option 2
```

Or directly:
```bash
python -m streamlit run streamlit_app_final.py
```

### Access the App:
- **URL:** http://localhost:8502
- **Email:** demo@example.com
- **Password:** demo123

### Features:
- ✅ Single image upload and analysis
- ✅ Batch analysis (multiple images at once)
- ✅ User authentication with email login
- ✅ Analysis history and statistics dashboard
- ✅ Visual comparisons (original, reconstructed, anomaly maps)
- ✅ CSV export for results
- ✅ Professional dark theme interface

---

## 📊 Comparison

| Feature | Terminal | Website |
|---------|----------|---------|
| Single image analysis | ✅ | ✅ |
| Batch analysis | ❌ | ✅ |
| User authentication | ❌ | ✅ |
| History tracking | ❌ | ✅ |
| Visual interface | ❌ | ✅ |
| CSV export | ✅ | ✅ |
| Batch statistics | ❌ | ✅ |
| Easy to use | ✅ | ✅ |

---

## 📁 Test Images

Available in your project folder:

1. **actual_normal_xray.jpg** - Real NORMAL X-ray (should show LOW RISK)
2. **low_risk_realistic.jpg** - Synthetic normal pattern
3. **low_risk_sample.jpg** - Simple synthetic image

---

## 🔧 Troubleshooting

### Terminal Mode Issues:
- If image not found: Provide full path or ensure image is in project folder
- If model not loading: Make sure `pneumonia_autoencoder_model.keras` exists

### Website Mode Issues:
- Port 8502 already in use: Change port with `--server.port 8503`
- Database error: Delete `pneumonia_users.db` to reset

---

## Example Workflow

### Using Terminal Mode:
```bash
# Analyze one image
python cli_analysis.py patient1.jpg

# Analyze and save results
python cli_analysis.py patient2.jpg -o patient2_results.csv

# Analyze another
python cli_analysis.py patient3.jpg -o patient3_results.csv
```

### Using Website Mode:
```bash
# Start the server
python launcher.py
# Choose option 2

# Then:
# 1. Login with demo@example.com / demo123
# 2. Go to ANALYZE tab
# 3. Select Batch Analysis mode
# 4. Upload multiple images
# 5. Click ANALYZE ALL
# 6. Export results as CSV
```

---

## 📝 Notes

- Both modes use the same trained model
- Terminal mode is faster for scripting/automation
- Website mode better for interactive analysis and batch processing
- All analysis data from website is stored in SQLite database
- CSV exports maintain consistent format between both modes
