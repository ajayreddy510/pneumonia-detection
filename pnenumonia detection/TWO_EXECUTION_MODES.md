# 🫁 Pneumonia Detection: TWO EXECUTION MODES

You now have **two ways** to run the pneumonia detection system:

---

## ⚡ QUICK SETUP (Required First Time)

### Step 1: Install Streamlit Dependency
```powershell
pip install streamlit
```

### Step 2: Train and Save the Model (ONE TIME ONLY)
```powershell
cd "c:\Users\satya sai\OneDrive\Desktop\pnenumonia detection\pnenumonia detection"
python train_and_save_model.py
```

**What happens:**
- Downloads the chest X-ray dataset (~2.29GB) if not cached
- Trains the autoencoder on normal images (10 epochs, ~5-10 minutes)
- Saves the model as `pneumonia_autoencoder_model.h5`
- Prints test results

After this completes, you have a saved model ready for both modes!

---

## MODE 1️⃣: TERMINAL EXECUTION (Full Analysis)

### Purpose
Complete statistical analysis of pneumonia detection with baselines and visualizations.

### Command
```powershell
python pneumonia_autoencoder.py
```

### What It Does
✅ Trains model from scratch (or loads if pretrained)  
✅ Computes MSE & SSIM reconstruction errors  
✅ Generates 7 visualization PNG files  
✅ Runs baseline comparisons (PCA, Isolation Forest)  
✅ Performs statistical testing (bootstrap CI, permutation tests)  
✅ Outputs detailed metrics to console  

### Duration
- **First run**: 5-10 minutes (includes dataset download)
- **Subsequent runs**: 2-3 minutes (uses cached dataset)

### Output
```
Mean reconstruction error (test): 0.004525
ROC-AUC (bootstrap mean): 0.699 (95% CI: 0.617 – 0.775)
P-value for AUC > 0.5: 0.001
...
[7 PNG files generated: training_loss.png, roc_curve.png, etc.]
```

### Best For
- Research & publication
- Full statistical analysis
- Understanding model performance
- Batch training runs

---

## MODE 2️⃣: STREAMLIT WEB APP (Quick Inference)

### Purpose
Upload a single chest X-ray image and get instant pneumonia risk assessment.

### Command
```powershell
streamlit run streamlit_app.py
```

### What It Does
✅ Loads the pre-trained model instantly  
✅ Accepts image upload (JPG, PNG)  
✅ Analyzes image in real-time (~2-3 seconds)  
✅ Shows reconstruction + error heatmap  
✅ Computes MSE, SSIM, and Hybrid anomaly scores  
✅ Returns pneumonia risk level (LOW/MEDIUM/HIGH)  
✅ Interactive web interface  

### Duration
- Model load: ~5 seconds (first time session)
- Image analysis: ~2-3 seconds per image

### How to Use
1. Run command above
2. Browser opens to `http://localhost:8501`
3. Upload a chest X-ray image (drag & drop or click)
4. View results instantly:
   - Original image
   - Reconstructed image
   - Error heatmap
   - Anomaly scores
   - Risk classification

### Features
- 📊 3 anomaly score metrics (MSE, SSIM, Hybrid)
- 🎨 Color-coded risk levels (🟢 Low / 🟡 Medium / 🔴 High)
- 📈 Visual error heatmap
- ℹ️ Detailed model information
- ✅ Built-in disclaimers (research only, not clinical diagnosis)

### Best For
- Quick screening analysis
- Single image inference
- Demonstration/demo purposes
- Interactive exploration
- Non-programmatic usage

---

## COMPARISON TABLE

| Feature | Terminal Mode | Web App Mode |
|---------|--------|---------|
| **Purpose** | Full analysis + statistics | Quick inference |
| **Use Case** | Research, batch processing | Single image screening |
| **Speed** | 2-10 minutes | 2-3 seconds per image |
| **Output** | Console + 7 PNG files | Web interface |
| **Baselines** | Yes (PCA, Isolation Forest) | No |
| **Statistical Tests** | Yes (bootstrap, permutation) | No |
| **Model Saved** | Creates/uses model.h5 | Uses pre-trained model |
| **Retrains From Scratch** | Yes | No |
| **User Interface** | Command line | Interactive web UI |

---

## WORKFLOW RECOMMENDATION

### First Time Setup
1. Run `train_and_save_model.py` to create the saved model
2. Run both execution modes to understand the system

### Regular Use
- **For Research**: Use Terminal Mode
- **For Quick Screening**: Use Web App Mode
- **For Presentations/Demos**: Use Web App Mode
- **For Publications**: Use Terminal Mode (includes statistics)

---

## FILE STRUCTURE

```
pnenumonia detection/
│
├─ EXECUTION MODES:
│  ├─ train_and_save_model.py      [SETUP - Run first for web app]
│  ├─ streamlit_app.py              [MODE 2 - Web interface]
│  ├─ pneumonia_autoencoder.py      [MODE 1 - Terminal]
│  └─ pneumonia_supervised_classifier.py [Alternative approach]
│
├─ MODEL:
│  └─ pneumonia_autoencoder_model.h5 [Generated after training]
│
├─ DEPENDENCIES:
│  └─ requirements_web.txt           [Extra packages for web app]
│
├─ RESULTS:
│  ├─ [7 PNG visualizations]
│  ├─ results_summary.json
│  └─ results_supervised.json
│
└─ DOCUMENTATION:
   ├─ TWO_EXECUTION_MODES.md         [This file]
   ├─ README.md
   ├─ QUICKSTART.md
   └─ pneumonia_research_paper.tex
```

---

## TROUBLESHOOTING

### "Model not found" error in web app
**Solution**: Run `python train_and_save_model.py` first to create the saved model

### Streamlit not found
**Solution**: 
```powershell
pip install streamlit
```

### "dataset_download" error in train script
**Solution**: Ensure internet connection; kagglehub will cache the dataset after first download

### Web app slow to respond
**Possible causes**:
- First prediction after startup (normal, ~5 seconds to initialize)
- Large image file (compress to <5MB for best performance)
- System low on memory

### Model accuracy seems low
**Note**: 
- Model trained on pediatric X-rays specifically
- Performance may vary on adult X-rays or different equipment
- Always consult radiologist for actual diagnosis

---

## NEXT STEPS

### Option A: Use Terminal Mode
```powershell
python pneumonia_autoencoder.py
```

### Option B: Use Web App Mode
```powershell
python train_and_save_model.py  # First time only
streamlit run streamlit_app.py
```

### Option C: Do Both
Run both modes to see the full pipeline and quick inference working together!

---

## ADDITIONAL NOTES

✅ **Model is saved** after training - no need to retrain for web app  
✅ **Both modes work independently** - run either one after setup  
✅ **Web app is lightweight** - only loads pretrained weights  
⚠️ **For research use only** - do not use for actual clinical diagnosis  
ℹ️ **Questions?** Check README.md or model-specific docstrings

---

**Happy analyzing! 🫁**
