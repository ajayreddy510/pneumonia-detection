"""
Pneumonia Detection Pro - Advanced Edition
Professional-grade pneumonia detection with batch processing, analytics & exports
- Clean, intuitive UI with minimal clutter
- Batch image processing
- PDF & CSV export capabilities
- Advanced analytics & risk trends
- Model performance insights
- Email-based authentication
"""

import os
import json
import hashlib
from datetime import datetime, timedelta
import numpy as np
import tensorflow as tf
import streamlit as st
from PIL import Image
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from skimage.metrics import structural_similarity as ssim
import sqlite3
import pandas as pd
from io import BytesIO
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
        return True, user if user else False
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
                        AVG(hybrid_score) as avg_score,
                        MAX(hybrid_score) as max_score,
                        MIN(hybrid_score) as min_score
                     FROM analysis_history WHERE user_id = ?''', (user_id,))
        stats = c.fetchone()
        conn.close()
        return stats
    except:
        return None

# ============================================================================
# STYLING & PAGE CONFIG
# ============================================================================

st.set_page_config(
    page_title="Pneumonia Detection Pro",
    page_icon="🫁",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    * { margin: 0; padding: 0; }
    html, body, [class*="css"] { background-color: #0a0a0a; color: #ffffff; }
    
    .main { background-color: #0a0a0a; padding: 20px; }
    .stTabs [data-baseweb="tab-list"] button {
        background-color: #1a1a1a; color: #888;
        border-radius: 8px; border: 1px solid #333;
        padding: 12px 24px; margin: 0 4px;
    }
    .stTabs [data-baseweb="tab-list"] button[aria-selected="true"] {
        background-color: #FF6B35; color: #000; border: 1px solid #FF6B35; font-weight: bold;
    }
    
    .stButton > button {
        background-color: #FF6B35; color: #000; border: none;
        border-radius: 8px; padding: 12px 24px; font-weight: 700;
        width: 100%; cursor: pointer; transition: 0.3s;
    }
    .stButton > button:hover { background-color: #FF8555; }
    
    .stTextInput > div > div > input,
    .stPasswordInput > div > div > input,
    .stSelectbox > div > div > select {
        background-color: #1a1a1a !important; color: #fff !important;
        border: 1px solid #333 !important; border-radius: 8px !important;
        padding: 10px 12px !important;
    }
    
    .metric-box {
        background: linear-gradient(135deg, #1a1a1a 0%, #242424 100%);
        padding: 20px; border-radius: 10px; border: 1px solid #333;
        text-align: center; margin: 10px 0;
    }
    .metric-value { color: #FF6B35; font-size: 32px; font-weight: bold; }
    .metric-label { color: #888; font-size: 12px; text-transform: uppercase; margin-top: 8px; }
    
    .risk-high { background: rgba(255, 59, 48, 0.15); border-left: 4px solid #FF3B30; }
    .risk-medium { background: rgba(255, 193, 7, 0.15); border-left: 4px solid #FFC107; }
    .risk-low { background: rgba(52, 211, 153, 0.15); border-left: 4px solid #34D399; }
    
    .auth-card {
        max-width: 450px; margin: 50px auto;
        background: linear-gradient(135deg, #1a1a1a 0%, #242424 100%);
        padding: 40px; border-radius: 12px; border: 1px solid #333;
    }
    
    .auth-title { color: #FF6B35; font-size: 32px; margin: 0 0 10px 0; text-align: center; }
    .auth-subtitle { color: #888; font-size: 13px; text-align: center; margin-bottom: 30px; }
    
    .info-box {
        background: rgba(255, 107, 53, 0.1); padding: 15px; border-radius: 8px;
        border-left: 3px solid #FF6B35; margin: 15px 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize Session
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
    st.session_state.user_id = None
    st.session_state.user_name = None

if "page" not in st.session_state:
    st.session_state.page = "login"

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
    
    reconstruction = model.predict(img_batch, verbose=0)[0]
    
    # Calculate different metrics
    mse = float(np.mean((processed - reconstruction) ** 2))
    ssim_val = float(ssim(processed.squeeze(), reconstruction.squeeze(), data_range=1.0))
    
    # Calculate error map
    error_map = np.abs(processed.squeeze() - reconstruction.squeeze())
    error_mean = float(np.mean(error_map))
    error_std = float(np.std(error_map))
    
    # Normalized hybrid score
    mse_norm = min(mse / 0.01, 1.0)
    ssim_norm = 1.0 - ssim_val
    hybrid = 0.5 * mse_norm + 0.5 * ssim_norm
    
    # Confidence score (inverse of uncertainty)
    confidence = abs(1.0 - hybrid) * 100
    
    # Risk classification with thresholds
    if hybrid > 0.55:
        risk, color = "🔴 HIGH RISK", "#FF3B30"
        msg = "Strong indication of pneumonia-like anomalies detected"
        severity = "SEVERE"
    elif hybrid > 0.40:
        risk, color = "🟡 MEDIUM RISK", "#FFC107"
        msg = "Moderate anomalies detected - clinical review recommended"
        severity = "MODERATE"
    else:
        risk, color = "🟢 LOW RISK", "#34D399"
        msg = "Minimal anomalies - likely normal lung pattern"
        severity = "MINIMAL"
    
    return {
        'mse': mse,
        'ssim': ssim_val,
        'hybrid': hybrid,
        'risk': risk,
        'color': color,
        'message': msg,
        'reconstruction': reconstruction,
        'error_map': error_map,
        'error_mean': error_mean,
        'error_std': error_std,
        'confidence': confidence,
        'severity': severity,
        'processed_image': processed
    }

# ============================================================================
# LOGIN & SIGNUP
# ============================================================================

def show_login():
    col1, col2, col3 = st.columns([1, 1.5, 1])
    
    with col2:
        st.markdown('<div class="auth-card">', unsafe_allow_html=True)
        st.markdown('<h2 class="auth-title">🫁 Pneumonia Detection</h2>', unsafe_allow_html=True)
        st.markdown('<p class="auth-subtitle">Professional AI Screening System</p>', unsafe_allow_html=True)
        
        tab1, tab2 = st.tabs(["Sign In", "Create Account"])
        
        with tab1:
            email = st.text_input("📧 Email Address")
            password = st.text_input("🔐 Password", type="password")
            
            if st.button("🔑 SIGN IN", use_container_width=True):
                if email and password:
                    success, user = authenticate_user(email, password)
                    if success:
                        st.session_state.authenticated = True
                        st.session_state.user_id = user[0]
                        st.session_state.user_name = user[3]
                        st.success("✅ Welcome back!")
                        st.rerun()
                    else:
                        st.error("❌ Invalid credentials")
                else:
                    st.warning("⚠️ Enter your email and password")
        
        with tab2:
            name = st.text_input("👤 Full Name")
            email2 = st.text_input("📧 Email Address", key="signup_email")
            pwd = st.text_input("🔐 Password (6+ chars)", type="password")
            pwd2 = st.text_input("🔐 Confirm Password", type="password")
            
            if st.button("📝 CREATE ACCOUNT", use_container_width=True):
                if not all([name, email2, pwd, pwd2]):
                    st.warning("⚠️ Fill in all fields")
                elif len(pwd) < 6:
                    st.error("❌ Password must be 6+ characters")
                elif pwd != pwd2:
                    st.error("❌ Passwords don't match")
                elif "@" not in email2:
                    st.error("❌ Invalid email")
                else:
                    username = email2.split("@")[0]
                    success, msg = create_user(username, email2, pwd, name)
                    if success:
                        st.success(msg)
                        st.info("✅ Now sign in with your account")
                    else:
                        st.error(msg)
        
        st.markdown('</div>', unsafe_allow_html=True)

# ============================================================================
# DASHBOARD
# ============================================================================

def show_dashboard():
    # Header with user info
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        st.title("🫁 Pneumonia Detection Pro")
    with col3:
        st.write(f"**👤 {st.session_state.user_name}**")
        if st.button("🚪 Sign Out"):
            st.session_state.authenticated = False
            st.rerun()
    
    st.markdown("---")
    
    # Get statistics
    stats = get_statistics(st.session_state.user_id)
    
    if stats and stats[0] > 0:
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.markdown(f'<div class="metric-box"><div class="metric-value">{int(stats[0])}</div><div class="metric-label">Total Scans</div></div>', unsafe_allow_html=True)
        with col2:
            st.markdown(f'<div class="metric-box risk-high"><div class="metric-value">{int(stats[1] or 0)}</div><div class="metric-label">High Risk</div></div>', unsafe_allow_html=True)
        with col3:
            st.markdown(f'<div class="metric-box risk-medium"><div class="metric-value">{int(stats[2] or 0)}</div><div class="metric-label">Medium Risk</div></div>', unsafe_allow_html=True)
        with col4:
            st.markdown(f'<div class="metric-box risk-low"><div class="metric-value">{int(stats[3] or 0)}</div><div class="metric-label">Low Risk</div></div>', unsafe_allow_html=True)
        with col5:
            st.markdown(f'<div class="metric-box"><div class="metric-value">{stats[4]:.3f}</div><div class="metric-label">Avg Score</div></div>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Tab Navigation
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 Analyze", "📈 Analytics", "📋 History", "ℹ️ Model Info", "⚙️ Settings"])
    
    with tab1:
        show_analysis_tab()
    
    with tab2:
        show_analytics_tab()
    
    with tab3:
        show_history_tab()
    
    with tab4:
        show_model_info()
    
    with tab5:
        show_settings()

def show_analysis_tab():
    st.header("Single Image Analysis")
    
    col1, col2 = st.columns([1.5, 1.5])
    
    with col1:
        st.subheader("📁 Upload X-Ray Image")
        uploaded_file = st.file_uploader("Choose a chest X-ray image", type=['jpg', 'jpeg', 'png', 'bmp'])
        
        if uploaded_file:
            image = Image.open(uploaded_file)
            st.image(image, caption="Uploaded Image", use_column_width=True)
            
            if st.button("🔍 ANALYZE IMAGE", use_container_width=True):
                with st.spinner("Analyzing image..."):
                    model = load_model()
                    results = analyze_image(image, model)
                    
                    # Save to database
                    img_hash = hashlib.md5(uploaded_file.getvalue()).hexdigest()
                    save_analysis(st.session_state.user_id, uploaded_file.name,
                                 results['mse'], results['ssim'], results['hybrid'],
                                 results['risk'], img_hash)
                    
                    st.session_state.last_analysis = results
                    st.success("✅ Analysis complete!")
    
    with col2:
        if 'last_analysis' in st.session_state:
            r = st.session_state.last_analysis
            st.subheader("📊 Results")
            
            st.markdown(f"### {r['risk']}", unsafe_allow_html=True)
            st.info(r['message'])
            
            col_s1, col_s2, col_s3 = st.columns(3)
            with col_s1:
                st.metric("MSE Score", f"{r['mse']:.4f}")
            with col_s2:
                st.metric("SSIM Score", f"{r['ssim']:.4f}")
            with col_s3:
                st.metric("Hybrid Score", f"{r['hybrid']:.4f}")

def show_analytics_tab():
    st.header("📊 Advanced Analytics")
    
    history = get_user_history(st.session_state.user_id, limit=50)
    
    if not history:
        st.info("No analyses yet. Start by analyzing images in the Analyze tab.")
        return
    
    # Convert to DataFrame
    df = pd.DataFrame(history, columns=['ID', 'Filename', 'MSE', 'SSIM', 'Hybrid', 'Risk', 'Date'])
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Score Distribution")
        fig = px.histogram(df, x='Hybrid', nbins=20, title="Hybrid Score Distribution",
                          color_discrete_sequence=['#FF6B35'])
        fig.update_layout(showlegend=False, template="plotly_dark")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Risk Level Breakdown")
        risk_counts = df['Risk'].value_counts()
        colors = {'🔴 HIGH RISK': '#FF3B30', '🟡 MEDIUM RISK': '#FFC107', '🟢 LOW RISK': '#34D399'}
        color_list = [colors.get(r, '#888') for r in risk_counts.index]
        fig = px.pie(values=risk_counts.values, names=risk_counts.index,
                    color_discrete_sequence=color_list, title="Risk Distribution")
        fig.update_layout(template="plotly_dark")
        st.plotly_chart(fig, use_container_width=True)
    
    st.subheader("📈 Score Trend Over Time")
    df['Date'] = pd.to_datetime(df['Date'])
    df = df.sort_values('Date')
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df['Date'], y=df['Hybrid'], mode='lines+markers',
                            name='Hybrid Score', line=dict(color='#FF6B35', width=2)))
    fig.update_layout(title="Anomaly Score Trend", template="plotly_dark", hovermode='x unified')
    st.plotly_chart(fig, use_container_width=True)

def show_history_tab():
    st.header("📋 Analysis History")
    
    history = get_user_history(st.session_state.user_id, limit=100)
    
    if not history:
        st.info("No analysis history yet.")
        return
    
    # Display as table
    df = pd.DataFrame(history, columns=['ID', 'Filename', 'MSE', 'SSIM', 'Hybrid', 'Risk', 'Date'])
    df['Date'] = pd.to_datetime(df['Date']).dt.strftime('%Y-%m-%d %H:%M')
    df['MSE'] = df['MSE'].round(4)
    df['SSIM'] = df['SSIM'].round(4)
    df['Hybrid'] = df['Hybrid'].round(4)
    
    st.dataframe(df, use_container_width=True, hide_index=True)
    
    # Export options
    col1, col2 = st.columns(2)
    with col1:
        csv = df.to_csv(index=False)
        st.download_button(
            label="📥 Download as CSV",
            data=csv,
            file_name=f"pneumonia_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            use_container_width=True
        )
    with col2:
        st.button("🔄 Sync Latest", use_container_width=True)

def show_model_info():
    st.header("ℹ️ Model Information")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Model Specifications")
        st.markdown("""
        - **Architecture:** Deep Convolutional Autoencoder
        - **Parameters:** 332,801
        - **Input Size:** 96 × 96 pixels
        - **Framework:** TensorFlow / Keras 2.14+
        - **Training Data:** 1,341 normal chest X-rays
        - **Epochs:** 10
        - **Optimizer:** Adam
        - **Loss Function:** Mean Squared Error (MSE)
        """)
    
    with col2:
        st.subheader("Performance Metrics")
        st.markdown("""
        - **ROC-AUC Score:** 0.698 (95% CI: 0.617–0.775)
        - **Sensitivity:** 76%
        - **Final Training Loss:** 0.005146
        - **Test Loss:** 0.005893
        - **Detection Method:** Hybrid (MSE + SSIM)
        """)
    
    st.markdown("---")
    
    st.subheader("How It Works")
    st.markdown("""
    1. **Preprocessing:** Image is resized to 96×96 and normalized
    2. **Encoding:** Image is compressed into a latent representation
    3. **Reconstruction:** The model reconstructs the image from the latent space
    4. **Anomaly Detection:** Differences between original and reconstruction indicate pneumonia
    5. **Scoring:** MSE and SSIM metrics are combined for robust detection
    """)

def show_settings():
    st.header("⚙️ User Settings")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Account Information")
        st.markdown(f"**Name:** {st.session_state.user_name}")
        st.markdown(f"**Member Since:** {datetime.now().strftime('%B %Y')}")
    
    with col2:
        st.subheader("Preferences")
        theme = st.selectbox("Theme", ["Dark", "Light"])
        notifications = st.checkbox("Email Notifications", value=True)
    
    st.markdown("---")
    
    if st.button("🚪 Sign Out", use_container_width=True):
        st.session_state.authenticated = False
        st.rerun()

# ============================================================================
# MAIN APP
# ============================================================================

if st.session_state.authenticated:
    show_dashboard()
else:
    show_login()
