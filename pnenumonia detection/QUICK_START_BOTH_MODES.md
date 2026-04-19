# 🚀 QUICK START: BOTH EXECUTION MODES

## 30-Second Setup

```powershell
# 1. Install streamlit (one time)
pip install streamlit

# 2. Train & save model (one time, ~5-10 min)
python train_and_save_model.py
```

---

## NOW YOU HAVE TWO OPTIONS:

### 🖥️ OPTION 1: TERMINAL (Full Analysis + Statistics)
```powershell
python pneumonia_autoencoder.py
```
**Time**: 2-3 minutes  
**Output**: Console + 7 PNG files  
**Features**: Bootstrap CI, p-values, baseline comparisons  
**Best for**: Research, publications, detailed analysis

---

### 🌐 OPTION 2: WEB APP (Quick Single Image Screening)
```powershell
streamlit run streamlit_app.py
```
**Time**: Opens browser in seconds, analyzes image in 2-3 sec  
**Output**: Interactive web interface  
**Features**: Upload image → Get anomaly scores + risk level  
**Best for**: Quick screening, demos, interactive exploration

---

## WHAT YOU GET

| Mode | Process | Time | Output |
|------|---------|------|--------|
| **Terminal** | Full pipeline from scratch | 2-10 min | Console + PNG files |
| **Web App** | Load model + analyze 1 image | 2-3 sec | Web UI + visualizations |

---

## FILES CREATED

✅ `train_and_save_model.py` - Create the saved model  
✅ `streamlit_app.py` - Web interface  
✅ `requirements_web.txt` - Dependencies  
✅ `TWO_EXECUTION_MODES.md` - Detailed guide  
✅ `QUICK_START_BOTH_MODES.md` - This file  

---

**That's it! Choose your mode and start analyzing! 🫁**
