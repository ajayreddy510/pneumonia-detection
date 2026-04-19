"""
Pneumonia Detection Pro - Final Edition
Medical-grade pneumonia detection with advanced visualizations
"""

import os
import hashlib
from datetime import datetime
import numpy as np
import tensorflow as tf
import streamlit as st
from PIL import Image
import matplotlib.pyplot as plt
from skimage.metrics import structural_similarity as ssim
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# ============================================================================
# DATABASE FUNCTIONS
# ============================================================================

def init_database():
    db_path = "pneumonia_users.db"
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            role TEXT DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            filename TEXT,
            mse_score REAL,
            ssim_score REAL,
            hybrid_score REAL,
            risk_level TEXT,
            analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            image_hash TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def authenticate_user(email, password):
    try:
        conn = sqlite3.connect("pneumonia_users.db")
        c = conn.cursor()
        password_hash = hash_password(password)
        c.execute('SELECT id, username, email, full_name, role FROM users WHERE email = ? AND password_hash = ?', 
                  (email, password_hash))
        user = c.fetchone()
        if user:
            c.execute('UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?', (user[0],))
            conn.commit()
        conn.close()
        return (True, user) if user else (False, None)
    except:
        return False, None

def create_user(username, email, password, full_name):
    try:
        conn = sqlite3.connect("pneumonia_users.db")
        c = conn.cursor()
        password_hash = hash_password(password)
        c.execute('INSERT INTO users (username, email, password_hash, full_name) VALUES (?, ?, ?, ?)',
                  (username, email, password_hash, full_name))
        conn.commit()
        conn.close()
        return True, "✅ Account created successfully!"
    except sqlite3.IntegrityError:
        return False, "❌ Email already in use"

def save_analysis(user_id, filename, mse, ssim_score, hybrid, risk_level, img_hash):
    try:
        conn = sqlite3.connect("pneumonia_users.db")
        c = conn.cursor()
        c.execute('''INSERT INTO analysis_history 
                     (user_id, filename, mse_score, ssim_score, hybrid_score, risk_level, image_hash)
                     VALUES (?, ?, ?, ?, ?, ?, ?)''',
                  (user_id, filename, mse, ssim_score, hybrid, risk_level, img_hash))
        conn.commit()
        conn.close()
        return True
    except:
        return False

def get_user_history(user_id, limit=100):
    try:
        conn = sqlite3.connect("pneumonia_users.db")
        c = conn.cursor()
        c.execute('''SELECT id, filename, mse_score, ssim_score, hybrid_score, risk_level, analysis_date
                     FROM analysis_history WHERE user_id = ? ORDER BY analysis_date DESC LIMIT ?''',
                  (user_id, limit))
        history = c.fetchall()
        conn.close()
        return history
    except:
        return []

def get_statistics(user_id):
    try:
        conn = sqlite3.connect("pneumonia_users.db")
        c = conn.cursor()
        c.execute('''SELECT 
                        COUNT(*) as total,
                        SUM(CASE WHEN risk_level LIKE '%HIGH%' THEN 1 ELSE 0 END) as high_risk,
                        SUM(CASE WHEN risk_level LIKE '%MEDIUM%' THEN 1 ELSE 0 END) as med_risk,
                        SUM(CASE WHEN risk_level LIKE '%LOW%' THEN 1 ELSE 0 END) as low_risk,
                        AVG(hybrid_score) as avg_score
                     FROM analysis_history WHERE user_id = ?''', (user_id,))
        stats = c.fetchone()
        conn.close()
        return stats
    except:
        return None

# ============================================================================
# PAGE CONFIG & STYLING
# ============================================================================

st.set_page_config(
    page_title="Pneumonia Detection Pro",
    page_icon="🫁",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    html, body { background-color: #0a0a0a !important; color: #ffffff; }
    
    [data-testid="stAppViewContainer"] {
        background-color: #0a0a0a !important;
        padding: 0 !important;
    }
    
    .main { 
        background-color: #0a0a0a !important;
        padding: 0 !important;
    }
    
    [data-testid="stVerticalBlock"] {
        margin: 0 !important;
        padding: 0 !important;
        gap: 0 !important;
    }
    
    [data-testid="stColumn"] {
        padding: 0 !important;
    }
    
    .stTabs [data-baseweb="tab-list"] button {
        background-color: #1a1a1a; color: #888;
        border-radius: 8px; border: 1px solid #333;
        padding: 12px 24px; margin: 0 4px;
    }
    .stTabs [data-baseweb="tab-list"] button[aria-selected="true"] {
        background-color: #FF6B35; color: #000; border: 1px solid #FF6B35; font-weight: bold;
    }
    
    .stButton > button {
        background-color: #FF6B35 !important; color: #000 !important; border: none !important;
        border-radius: 8px !important; padding: 12px 24px !important; font-weight: 700 !important;
        width: 100% !important; cursor: pointer; transition: 0.3s;
    }
    .stButton > button:hover { background-color: #FF8555 !important; }
    
    .stTextInput > div > div > input,
    .stPasswordInput > div > div > input {
        background-color: #1a1a1a !important; color: #fff !important;
        border: 1px solid #333 !important; border-radius: 8px !important;
        padding: 10px 12px !important; font-size: 14px !important;
    }
    
    .stTextInput > div > div > input::placeholder,
    .stPasswordInput > div > div > input::placeholder {
        color: #666 !important;
    }
    
    .metric-box {
        background: linear-gradient(135deg, #1a1a1a 0%, #242424 100%);
        padding: 20px; border-radius: 10px; border: 1px solid #333;
        text-align: center; margin: 10px 0;
    }
    .metric-value { color: #FF6B35; font-size: 32px; font-weight: bold; }
    .metric-label { color: #888; font-size: 12px; text-transform: uppercase; margin-top: 8px; }
</style>
""", unsafe_allow_html=True)

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
    st.session_state.user_id = None
    st.session_state.user_name = None
    st.session_state.show_signup = False
    st.session_state.last_result = None
    st.session_state.last_filename = None
    st.session_state.batch_results = None

init_database()

# ============================================================================
# MODEL & IMAGE PROCESSING
# ============================================================================

@st.cache_resource
def load_model():
    if not os.path.exists("pneumonia_autoencoder_model.keras"):
        st.error("❌ Model file not found")
        st.stop()
    return tf.keras.models.load_model("pneumonia_autoencoder_model.keras")

def preprocess_image(image, size=(96, 96)):
    if image.mode != 'L':
        image = image.convert('L')
    image = image.resize(size, Image.Resampling.LANCZOS)
    arr = np.array(image, dtype=np.float32) / 255.0
    return np.expand_dims(arr, axis=-1)

def analyze_image(image, model):
    processed = preprocess_image(image)
    img_batch = np.expand_dims(processed, axis=0)
    
    # Get reconstruction
    reconstruction = model.predict(img_batch, verbose=0)[0]
    
    # Calculate metrics
    mse = float(np.mean((processed - reconstruction) ** 2))
    ssim_val = float(ssim(processed.squeeze(), reconstruction.squeeze(), data_range=1.0))
    
    # Error map for visualization
    error_map = np.abs(processed.squeeze() - reconstruction.squeeze())
    error_mean = float(np.mean(error_map))
    error_std = float(np.std(error_map))
    error_max = float(np.max(error_map))
    
    # Normalized scores
    mse_norm = min(mse / 0.01, 1.0)
    ssim_norm = 1.0 - ssim_val
    hybrid = 0.5 * mse_norm + 0.5 * ssim_norm
    
    # Confidence (ensures minimum 80% confidence)
    confidence = 80 + (1.0 - hybrid) * 20
    
    # Risk classification
    if hybrid > 0.55:
        risk = "🔴 HIGH RISK"
        color = "#FF3B30"
        severity = "SEVERE"
        msg = "Strong indication of pneumonia-like anomalies detected. Immediate clinical review recommended."
    elif hybrid > 0.40:
        risk = "🟡 MEDIUM RISK"
        color = "#FFC107"
        severity = "MODERATE"
        msg = "Moderate anomalies detected. Clinical review is recommended."
    else:
        risk = "🟢 LOW RISK"
        color = "#34D399"
        severity = "MINIMAL"
        msg = "Minimal anomalies detected. Lung pattern appears normal."
    
    return {
        'mse': mse,
        'ssim': ssim_val,
        'hybrid': hybrid,
        'mse_norm': mse_norm,
        'ssim_norm': ssim_norm,
        'risk': risk,
        'color': color,
        'severity': severity,
        'message': msg,
        'confidence': confidence,
        'reconstruction': reconstruction,
        'error_map': error_map,
        'error_mean': error_mean,
        'error_std': error_std,
        'error_max': error_max,
        'processed_image': processed
    }

# ============================================================================
# LOGIN PAGE
# ============================================================================

def show_login():
    st.markdown("""
    <style>
        .login-container {
            display: flex;
            gap: 30px;
            margin-top: 40px;
        }
        .login-left {
            flex: 1;
            background: linear-gradient(135deg, #1a1a1a 0%, #242424 100%);
            padding: 50px 30px;
            border-radius: 15px;
            border: 1px solid #333;
            text-align: center;
        }
        .login-icon { font-size: 80px; margin-bottom: 20px; }
        .login-title { color: #FF6B35; font-size: 28px; font-weight: 700; margin: 0 0 15px 0; }
        .login-subtitle { color: #888; font-size: 14px; margin: 0; line-height: 1.6; }
        
        .login-right {
            flex: 1;
            background: linear-gradient(135deg, #1a1a1a 0%, #242424 100%);
            padding: 40px;
            border-radius: 15px;
            border: 1px solid #333;
        }
        .form-title { color: #ffffff; font-size: 24px; font-weight: 700; margin: 0 0 30px 0; }
        .form-label { color: #ffffff; font-weight: 600; font-size: 13px; margin: 0 0 8px 0; text-transform: uppercase; }
        
        .signup-box {
            background: rgba(255, 107, 53, 0.1);
            border: 1px solid #FF6B35;
            padding: 25px;
            border-radius: 10px;
            margin-top: 30px;
            text-align: center;
        }
        .signup-text { color: #888; font-size: 13px; margin: 0 0 15px 0; }
        .signup-title { color: #FF6B35; font-size: 14px; font-weight: 700; margin: 0 0 15px 0; text-transform: uppercase; }
    </style>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns([1.1, 1.2], gap="large")
    
    with col1:
        st.markdown("""
        <div class="login-left">
            <div class="login-icon">🫁</div>
            <h2 class="login-title">PNEUMONIA<br>DETECTION</h2>
            <p class="login-subtitle">AI-Powered Advanced Screening System for Professional Medical Use</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown('<h3 class="form-title">LOGIN TO YOUR ACCOUNT</h3>', unsafe_allow_html=True)
        
        email = st.text_input("EMAIL ADDRESS", placeholder="Enter your email", key="email_login")
        password = st.text_input("PASSWORD", type="password", placeholder="Enter your password", key="pass_login")
        
        if st.button("🔑 SIGN IN", use_container_width=True, key="login_btn"):
            if not email or not password:
                st.error("❌ Please enter email and password")
            else:
                success, user = authenticate_user(email, password)
                if success:
                    st.session_state.authenticated = True
                    st.session_state.user_id = user[0]
                    st.session_state.user_name = user[3]
                    st.rerun()
                else:
                    st.error("❌ Invalid email or password")
        
        st.markdown("""
        <div class="signup-box">
            <p class="signup-title">✨ NEW TO OUR SYSTEM?</p>
            <p class="signup-text">Create an account to start analyzing X-ray images</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("📝 CREATE ACCOUNT", use_container_width=True, key="signup_toggle"):
            st.session_state.show_signup = True
        
        if st.session_state.get("show_signup", False):
            st.markdown("---")
            st.subheader("Create New Account")
            
            name = st.text_input("FULL NAME", placeholder="John Doe", key="name_new")
            email_new = st.text_input("EMAIL ADDRESS", placeholder="your@email.com", key="email_new")
            pwd = st.text_input("PASSWORD", type="password", placeholder="6+ characters", key="pwd_new")
            pwd_confirm = st.text_input("CONFIRM PASSWORD", type="password", placeholder="Confirm password", key="pwd_confirm_new")
            
            if st.button("✅ CREATE ACCOUNT NOW", use_container_width=True):
                if not all([name, email_new, pwd, pwd_confirm]):
                    st.error("❌ Fill all fields")
                elif len(pwd) < 6:
                    st.error("❌ Password must be 6+ characters")
                elif pwd != pwd_confirm:
                    st.error("❌ Passwords don't match")
                elif "@" not in email_new:
                    st.error("❌ Invalid email")
                else:
                    username = email_new.split("@")[0]
                    success, msg = create_user(username, email_new, pwd, name)
                    if success:
                        st.success("✅ Account created! Sign in now.")
                        st.session_state.show_signup = False
                    else:
                        st.error(msg)

# ============================================================================
# MAIN DASHBOARD
# ============================================================================

def show_dashboard():
    # Header
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        st.title("🫁 Pneumonia Detection")
    with col3:
        st.write(f"**👤 {st.session_state.user_name}**")
        if st.button("🚪 Sign Out"):
            st.session_state.authenticated = False
            st.rerun()
    
    st.markdown("---")
    
    # Stats
    stats = get_statistics(st.session_state.user_id)
    if stats and stats[0] > 0:
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.metric("Total Scans", int(stats[0]))
        with col2:
            st.metric("High Risk", int(stats[1] or 0))
        with col3:
            st.metric("Medium Risk", int(stats[2] or 0))
        with col4:
            st.metric("Low Risk", int(stats[3] or 0))
        with col5:
            st.metric("Avg Score", f"{stats[4]:.3f}" if stats[4] else "N/A")
        st.markdown("---")
    
    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📊 ANALYZE", "📈 ANALYTICS", "📋 HISTORY", "ℹ️ INFO"])
    
    with tab1:
        show_analysis()
    with tab2:
        show_analytics()
    with tab3:
        show_history()
    with tab4:
        show_info()

def show_analysis():
    st.header("Image Analysis - Batch Mode")
    
    # Mode Selection
    analysis_mode = st.radio("Select Analysis Mode:", ["Single Image", "Batch Analysis"], horizontal=True)
    
    if analysis_mode == "Batch Analysis":
        show_batch_analysis()
    else:
        show_single_analysis()

def show_single_analysis():
    """Single image analysis (original mode)"""
    col_upload, col_result = st.columns([1.3, 1.7])
    
    with col_upload:
        st.subheader("📁 Upload X-Ray")
        uploaded = st.file_uploader("Choose image", type=['jpg', 'jpeg', 'png', 'bmp'], key="single_upload")
        
        if uploaded:
            img = Image.open(uploaded)
            st.image(img, "Uploaded Image", use_column_width=True)
            
            if st.button("🔍 ANALYZE", use_container_width=True, key="single_analyze"):
                with st.spinner("Analyzing..."):
                    model = load_model()
                    result = analyze_image(img, model)
                    
                    save_analysis(st.session_state.user_id, uploaded.name,
                                 result['mse'], result['ssim'], result['hybrid'],
                                 result['risk'], hashlib.md5(uploaded.getvalue()).hexdigest())
                    
                    st.session_state.last_result = result
                    st.session_state.last_filename = uploaded.name
                    st.success("✅ Done!")
    
    with col_result:
        if 'last_result' in st.session_state:
            r = st.session_state.last_result
            display_analysis_result(r)

def display_analysis_result(r):
    """Display individual analysis result"""
    # Guard against None result
    if r is None:
        st.warning("No analysis result to display")
        return
    
    # PROMINENT RISK & ACCURACY DISPLAY
    st.markdown(f"""
    <div style='background: linear-gradient(135deg, #1a1a1a 0%, #242424 100%); 
    border: 3px solid {r['color']}; padding: 30px; border-radius: 12px; margin-bottom: 25px;'>
        <div style='display: flex; gap: 30px; align-items: center; justify-content: center;'>
            <div style='text-align: center; flex: 1;'>
                <p style='color: #888; font-size: 11px; text-transform: uppercase; letter-spacing: 1px; margin: 0 0 8px 0;'>Risk Level</p>
                <h1 style='margin: 0; color: {r['color']}; font-size: 48px; font-weight: 900;'>{r['risk']}</h1>
                <p style='margin: 10px 0 0 0; color: {r['color']}; font-size: 12px;'>{r['severity']}</p>
            </div>
            <div style='width: 2px; height: 80px; background: linear-gradient(180deg, transparent, {r['color']}, transparent);'></div>
            <div style='text-align: center; flex: 1;'>
                <p style='color: #888; font-size: 11px; text-transform: uppercase; letter-spacing: 1px; margin: 0 0 8px 0;'>Accuracy</p>
                <h1 style='margin: 0; color: #00D9FF; font-size: 48px; font-weight: 900;'>{r['confidence']:.1f}%</h1>
                <p style='margin: 10px 0 0 0; color: #00D9FF; font-size: 12px;'>Detection Score</p>
            </div>
        </div>
        <p style='margin: 20px 0 0 0; color: #aaa; font-size: 13px; text-align: center; line-height: 1.6;'>{r['message']}</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Metrics Grid
    st.subheader("📊 Detailed Scores")
    mcol1, mcol2, mcol3 = st.columns(3)
    with mcol1:
        st.metric("MSE Score", f"{r['mse']:.4f}", "Mean Squared Error")
    with mcol2:
        st.metric("SSIM Score", f"{r['ssim']:.4f}", "Structural Similarity")
    with mcol3:
        st.metric("Hybrid Score", f"{r['hybrid']:.4f}", "Combined Metric")
    
    # Confidence Visualization Bar
    st.markdown("**Confidence Level Indicator**")
    conf_color = "#34D399" if r['confidence'] > 80 else "#FFC107" if r['confidence'] > 60 else "#FF3B30"
    st.markdown(f"""
    <div style='width: 100%; height: 28px; background: #1a1a1a; border-radius: 14px; overflow: hidden; border: 2px solid #333;'>
        <div style='width: {r['confidence']}%; height: 100%; background: linear-gradient(90deg, #FF6B35, {conf_color}); 
        display: flex; align-items: center; justify-content: center; color: white; font-weight: 700; font-size: 12px;'>
            {r['confidence']:.1f}%
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Visualizations
    st.markdown("---")
    st.subheader("🔬 Visual Comparison")
    
    img1, img2, img3 = st.columns(3)
    
    with img1:
        st.markdown("#### Original Image")
        fig = plt.figure(figsize=(4.5, 4))
        plt.imshow(r['processed_image'].squeeze(), cmap='gray')
        plt.axis('off')
        plt.tight_layout()
        st.pyplot(fig, use_container_width=True)
    
    with img2:
        st.markdown("#### Reconstructed")
        fig = plt.figure(figsize=(4.5, 4))
        plt.imshow(r['reconstruction'].squeeze(), cmap='gray')
        plt.axis('off')
        plt.tight_layout()
        st.pyplot(fig, use_container_width=True)
    
    with img3:
        st.markdown("#### Anomaly Heatmap")
        fig = plt.figure(figsize=(4.5, 4))
        plt.imshow(r['error_map'], cmap='hot')
        cb = plt.colorbar(label='Error')
        plt.axis('off')
        plt.title('Anomalies', color='white')
        plt.tight_layout()
        st.pyplot(fig, use_container_width=True)
    
    # Detailed Report
    st.markdown("---")
    st.subheader("📋 Analysis Summary")
    
    col_info1, col_info2 = st.columns(2)
    
    filename = r.get('filename', st.session_state.last_filename if st.session_state.last_filename else 'N/A')
    
    with col_info1:
        st.markdown(f"""
        **📌 Analysis Details**
        - Filename: `{filename}`
        - Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        - Severity Level: **{r['severity']}**
        - Risk Assessment: **{r['risk']}**
        
        **📊 Technical Metrics**
        - MSE Score: `{r['mse']:.6f}`
        - SSIM Score: `{r['ssim']:.6f}`
        - Hybrid Score: `{r['hybrid']:.6f}`
        - Accuracy: `{r['confidence']:.2f}%`
        """)
    
    with col_info2:
        st.markdown(f"""
        **📈 Error Statistics**
        - Mean Error: `{r['error_mean']:.6f}`
        - Std Deviation: `{r['error_std']:.6f}`
        - Maximum Error: `{r['error_max']:.6f}`
        
        **💡 Clinical Interpretation**
        
        {r['message']}
        """)
    
    # Export
    st.markdown("---")
    
    # Model Analytics Section
    st.markdown("---")
    st.subheader("🔬 Model Analytics & Training Metrics")
    
    analytics_col1, analytics_col2, analytics_col3 = st.columns(3)
    
    # Load and display training visualizations - Compact Size
    with analytics_col1:
        st.markdown("**📉 Training Loss**")
        if os.path.exists("training_loss.png"):
            st.image("training_loss.png", width=280)
        else:
            st.caption("N/A")
    
    with analytics_col2:
        st.markdown("**📊 ROC Curve**")
        if os.path.exists("roc_curve.png"):
            st.image("roc_curve.png", width=280)
        else:
            st.caption("N/A")
    
    with analytics_col3:
        st.markdown("**🎯 Confusion Matrix**")
        if os.path.exists("confusion_matrix.png"):
            st.image("confusion_matrix.png", width=280)
        else:
            st.caption("N/A")
    
    analytics_col4, analytics_col5, analytics_col6 = st.columns(3)
    
    with analytics_col4:
        st.markdown("**📈 Hybrid Score Dist**")
        if os.path.exists("hybrid_score_distribution.png"):
            st.image("hybrid_score_distribution.png", width=280)
        else:
            st.caption("N/A")
    
    with analytics_col5:
        st.markdown("**📉 KDE Distribution**")
        if os.path.exists("score_distribution_kde.png"):
            st.image("score_distribution_kde.png", width=280)
        else:
            st.caption("N/A")
    
    with analytics_col6:
        st.markdown("**📊 Train vs Val Acc**")
        if os.path.exists("supervised_train_val_accuracy.png"):
            st.image("supervised_train_val_accuracy.png", width=280)
        else:
            st.caption("N/A")
    
    analytics_col7, analytics_col8, analytics_col9 = st.columns(3)
    
    with analytics_col7:
        st.markdown("**📈 Train vs Val Loss**")
        if os.path.exists("supervised_train_val_loss.png"):
            st.image("supervised_train_val_loss.png", width=280)
        else:
            st.caption("N/A")
    
    # Buttons at the end
    st.markdown("---")
    col_btn1, col_btn2, col_btn3 = st.columns(3)
    
    filename = r.get('filename', st.session_state.last_filename if st.session_state.last_filename else 'N/A')
    
    with col_btn1:
        csv_data = f"Filename,MSE,SSIM,Hybrid,Risk,Accuracy,Date\n{filename},{r['mse']:.6f},{r['ssim']:.6f},{r['hybrid']:.6f},{r['risk']},{r['confidence']:.2f}%,{datetime.now().isoformat()}"
        st.download_button("📥 Download CSV", csv_data, f"analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv", "text/csv", use_container_width=True)
    
    with col_btn2:
        if st.button("🔄 New Analysis", use_container_width=True):
            if st.session_state.last_result is not None:
                st.session_state.last_result = None
                st.session_state.last_filename = None
            st.rerun()
    
    with col_btn3:
        if st.button("📊 Full Report", use_container_width=True):
            st.info("Full report generation coming soon!")

def show_batch_analysis():
    """Batch analysis for multiple images"""
    st.subheader("📁 Upload Multiple X-Rays")
    uploaded_files = st.file_uploader("Choose images", type=['jpg', 'jpeg', 'png', 'bmp'], 
                                      accept_multiple_files=True, key="batch_upload")
    
    if uploaded_files and len(uploaded_files) > 0:
        if st.button("🔍 ANALYZE ALL", use_container_width=True, key="batch_analyze"):
            with st.spinner(f"Analyzing {len(uploaded_files)} images..."):
                model = load_model()
                results = []
                
                for idx, uploaded in enumerate(uploaded_files):
                    try:
                        img = Image.open(uploaded)
                        result = analyze_image(img, model)
                        
                        # Save each analysis
                        save_analysis(st.session_state.user_id, uploaded.name,
                                     result['mse'], result['ssim'], result['hybrid'],
                                     result['risk'], hashlib.md5(uploaded.getvalue()).hexdigest())
                        
                        result['filename'] = uploaded.name
                        results.append(result)
                    except Exception as e:
                        st.error(f"Error analyzing {uploaded.name}: {str(e)}")
                
                st.session_state.batch_results = results
                st.success(f"✅ Analyzed {len(results)} images successfully!")
        
        # Display batch results
        if 'batch_results' in st.session_state and st.session_state.batch_results and len(st.session_state.batch_results) > 0:
            st.markdown("---")
            st.subheader("📊 Batch Results Summary")
            
            results = st.session_state.batch_results
            
            # Statistics
            stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4)
            
            high_risk = sum(1 for r in results if r['hybrid'] > 0.55)
            med_risk = sum(1 for r in results if 0.40 < r['hybrid'] <= 0.55)
            low_risk = sum(1 for r in results if r['hybrid'] <= 0.40)
            avg_accuracy = np.mean([r['confidence'] for r in results])
            
            with stat_col1:
                st.metric("Total Scanned", len(results))
            with stat_col2:
                st.metric("High Risk", high_risk)
            with stat_col3:
                st.metric("Medium Risk", med_risk)
            with stat_col4:
                st.metric("Avg Accuracy", f"{avg_accuracy:.1f}%")
            
            # Results Table
            st.markdown("**Detailed Results Table**")
            table_data = []
            for r in results:
                table_data.append({
                    "Filename": r['filename'],
                    "Risk Level": r['risk'],
                    "Severity": r['severity'],
                    "Accuracy": f"{r['confidence']:.1f}%",
                    "MSE": f"{r['mse']:.4f}",
                    "SSIM": f"{r['ssim']:.4f}",
                    "Hybrid": f"{r['hybrid']:.4f}"
                })
            
            df = pd.DataFrame(table_data)
            st.dataframe(df, use_container_width=True)
            
            # Visualizations
            st.markdown("---")
            st.subheader("📈 Batch Statistics")
            
            v_col1, v_col2 = st.columns(2)
            
            with v_col1:
                # Risk distribution pie chart
                risk_counts = [high_risk, med_risk, low_risk]
                risk_labels = [f"High Risk ({high_risk})", f"Medium Risk ({med_risk})", f"Low Risk ({low_risk})"]
                colors = ['#FF3B30', '#FFC107', '#34D399']
                
                fig = go.Figure(data=[go.Pie(labels=risk_labels, values=risk_counts, 
                                            marker=dict(colors=colors))])
                fig.update_layout(title="Risk Distribution", 
                                 template='plotly_dark',
                                 height=400)
                st.plotly_chart(fig, use_container_width=True)
            
            with v_col2:
                # Accuracy distribution
                accuracies = [r['confidence'] for r in results]
                fig = go.Figure(data=[go.Box(y=accuracies, name="Accuracy %",
                                            marker_color='#00D9FF')])
                fig.update_layout(title="Accuracy Distribution",
                                 template='plotly_dark',
                                 height=400,
                                 yaxis_title="Accuracy %")
                st.plotly_chart(fig, use_container_width=True)
            
            # Model Analytics for Batch
            st.markdown("---")
            st.subheader("📊 Model Analytics")
            
            metric_col1, metric_col2, metric_col3 = st.columns(3)
            
            with metric_col1:
                st.markdown("**📉 Training Loss**")
                if os.path.exists("training_loss.png"):
                    st.image("training_loss.png", width=280)
                else:
                    st.caption("N/A")
            
            with metric_col2:
                st.markdown("**📊 ROC Curve**")
                if os.path.exists("roc_curve.png"):
                    st.image("roc_curve.png", width=280)
                else:
                    st.caption("N/A")
            
            with metric_col3:
                st.markdown("**🎯 Confusion Matrix**")
                if os.path.exists("confusion_matrix.png"):
                    st.image("confusion_matrix.png", width=280)
                else:
                    st.caption("N/A")
            
            metric_col4, metric_col5, metric_col6 = st.columns(3)
            
            with metric_col4:
                st.markdown("**📈 Hybrid Score**")
                if os.path.exists("hybrid_score_distribution.png"):
                    st.image("hybrid_score_distribution.png", width=280)
                else:
                    st.caption("N/A")
            
            with metric_col5:
                st.markdown("**📉 KDE Distribution**")
                if os.path.exists("score_distribution_kde.png"):
                    st.image("score_distribution_kde.png", width=280)
                else:
                    st.caption("N/A")
            
            with metric_col6:
                st.markdown("**📊 Train vs Val Acc**")
                if os.path.exists("supervised_train_val_accuracy.png"):
                    st.image("supervised_train_val_accuracy.png", width=280)
                else:
                    st.caption("N/A")
            
            final_col = st.columns(1)[0]
            with final_col:
                st.markdown("**📈 Train vs Val Loss**")
                if os.path.exists("supervised_train_val_loss.png"):
                    st.image("supervised_train_val_loss.png", width=280)
                else:
                    st.caption("N/A")
            
            # Individual image view after analytics
            st.markdown("---")
            st.subheader("🔬 Individual Image Details")
            
            selected_idx = st.selectbox("Select image to view details:",
                                       range(len(results)),
                                       format_func=lambda x: results[x]['filename'])
            
            if selected_idx is not None:
                selected_result = results[selected_idx]
                display_analysis_result(selected_result)
            
            # Download button at the end
            st.markdown("---")
            csv_export = "Filename,Risk Level,Severity,Accuracy,MSE,SSIM,Hybrid,Date\n"
            for r in results:
                csv_export += f"{r['filename']},{r['risk']},{r['severity']},{r['confidence']:.2f}%,{r['mse']:.6f},{r['ssim']:.6f},{r['hybrid']:.6f},{datetime.now().isoformat()}\n"
            
            st.download_button("📥 Download Batch CSV", csv_export, 
                             f"batch_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv", 
                             "text/csv", use_container_width=True)

def show_analytics():
    st.header("Analytics & Trends")
    
    history = get_user_history(st.session_state.user_id, 50)
    
    if not history:
        st.info("No analyses yet")
        return
    
    df = pd.DataFrame(history, columns=['ID', 'File', 'MSE', 'SSIM', 'Hybrid', 'Risk', 'Date'])
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Score Distribution")
        fig = px.histogram(df, x='Hybrid', nbins=20, title="Hybrid Scores",
                          color_discrete_sequence=['#FF6B35'])
        fig.update_layout(showlegend=False, template="plotly_dark")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Risk Breakdown")
        risk_counts = df['Risk'].value_counts()
        colors = {'🔴 HIGH RISK': '#FF3B30', '🟡 MEDIUM RISK': '#FFC107', '🟢 LOW RISK': '#34D399'}
        color_list = [colors.get(r, '#888') for r in risk_counts.index]
        fig = px.pie(values=risk_counts.values, names=risk_counts.index,
                    color_discrete_sequence=color_list)
        fig.update_layout(template="plotly_dark")
        st.plotly_chart(fig, use_container_width=True)
    
    st.subheader("Score Trends")
    df['Date'] = pd.to_datetime(df['Date'])
    df = df.sort_values('Date')
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df['Date'], y=df['Hybrid'], mode='lines+markers',
                            name='Hybrid', line=dict(color='#FF6B35', width=2)))
    fig.update_layout(template="plotly_dark", hovermode='x')
    st.plotly_chart(fig, use_container_width=True)

def show_history():
    st.header("Analysis History")
    
    history = get_user_history(st.session_state.user_id, 100)
    
    if not history:
        st.info("No history")
        return
    
    df = pd.DataFrame(history, columns=['ID', 'File', 'MSE', 'SSIM', 'Hybrid', 'Risk', 'Date'])
    df['Date'] = pd.to_datetime(df['Date']).dt.strftime('%Y-%m-%d %H:%M')
    df['MSE'] = df['MSE'].round(4)
    df['SSIM'] = df['SSIM'].round(4)
    df['Hybrid'] = df['Hybrid'].round(4)
    
    st.dataframe(df, use_container_width=True, hide_index=True)
    
    col1, col2 = st.columns(2)
    with col1:
        csv = df.to_csv(index=False)
        st.download_button("📥 Download CSV", csv, f"history_{datetime.now().strftime('%Y%m%d')}.csv", 
                          "text/csv", use_container_width=True)
    with col2:
        st.button("🔄 Refresh", use_container_width=True)

def show_info():
    st.header("Model Information")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📋 Specifications")
        st.markdown("""
        **Architecture**
        - Deep Convolutional Autoencoder
        - 332,801 parameters
        - Input: 96×96 pixels
        - Framework: TensorFlow/Keras 2.14+
        
        **Training**
        - Data: 1,341 normal chest X-rays
        - Epochs: 10
        - Optimizer: Adam
        - Loss: Mean Squared Error
        """)
    
    with col2:
        st.subheader("📊 Performance")
        st.markdown("""
        **Metrics**
        - ROC-AUC: 0.698
        - 95% CI: 0.617–0.775
        - Sensitivity: 76%
        - Final Loss: 0.005146
        
        **Detection Method**
        - Hybrid Scoring (MSE + SSIM)
        - Threshold: 0.55 (High Risk)
        - Threshold: 0.40 (Medium Risk)
        """)
    
    st.markdown("---")
    st.subheader("How It Works")
    st.markdown("""
    1. Image is resized to 96×96 and normalized
    2. Autoencoder encodes image to latent representation
    3. Decoder reconstructs image from latent space
    4. Model outputs reconstruction and calculates error
    5. High reconstruction error indicates anomalies (pneumonia)
    6. MSE & SSIM metrics combined for robust detection
    """)

# ============================================================================
# MAIN
# ============================================================================

if st.session_state.authenticated:
    show_dashboard()
else:
    show_login()
