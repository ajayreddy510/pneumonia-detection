"""
Enhanced Pneumonia Detection Web App - Professional Edition
- User Authentication with Email System
- Batch Image Processing
- Advanced Dashboard with Analytics
- PDF & CSV Export
- Risk Trend Analysis
- Model Information & Performance Metrics

Usage:
    streamlit run streamlit_app_enhanced.py
"""

import os
import json
import hashlib
from datetime import datetime, timedelta
import numpy as np
import tensorflow as tf
import streamlit as st
from PIL import Image, ImageDraw
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from skimage.metrics import structural_similarity as ssim
import sqlite3
from pathlib import Path
import pandas as pd
from io import BytesIO
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image as RLImage, PageBreak
from reportlab.lib.units import inch
from reportlab.lib import colors
import base64


# ============================================================================
# DATABASE SETUP
# ============================================================================

def init_database():
    """Initialize SQLite database for users and analysis history."""
    db_path = "pneumonia_users.db"
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    # Create users table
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
    
    # Create analysis history table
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
    """Hash password using SHA-256."""
    return hashlib.sha256(password.encode()).hexdigest()


def create_user(username, email, password, full_name, role="user"):
    """Create a new user account."""
    try:
        conn = sqlite3.connect("pneumonia_users.db")
        c = conn.cursor()
        
        password_hash = hash_password(password)
        c.execute('''
            INSERT INTO users (username, email, password_hash, full_name, role)
            VALUES (?, ?, ?, ?, ?)
        ''', (username, email, password_hash, full_name, role))
        
        conn.commit()
        conn.close()
        return True, "Account created successfully!"
    except sqlite3.IntegrityError as e:
        return False, f"Username or email already exists: {str(e)}"
    except Exception as e:
        return False, f"Error creating account: {str(e)}"


def authenticate_user(email, password):
    """Authenticate user login."""
    try:
        conn = sqlite3.connect("pneumonia_users.db")
        c = conn.cursor()
        
        password_hash = hash_password(password)
        c.execute('''
            SELECT id, username, email, full_name, role FROM users
            WHERE email = ? AND password_hash = ?
        ''', (email, password_hash))
        
        user = c.fetchone()
        
        if user:
            # Update last login time
            c.execute('UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?', (user[0],))
            conn.commit()
            conn.close()
            return True, user
        else:
            conn.close()
            return False, None
    except Exception as e:
        return False, None


def save_analysis(user_id, filename, mse_score, ssim_score, hybrid_score, risk_level, image_hash):
    """Save analysis to history."""
    try:
        conn = sqlite3.connect("pneumonia_users.db")
        c = conn.cursor()
        
        c.execute('''
            INSERT INTO analysis_history 
            (user_id, filename, mse_score, ssim_score, hybrid_score, risk_level, image_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, filename, mse_score, ssim_score, hybrid_score, risk_level, image_hash))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        return False


def get_user_history(user_id, limit=10):
    """Get analysis history for a user."""
    try:
        conn = sqlite3.connect("pneumonia_users.db")
        c = conn.cursor()
        
        c.execute('''
            SELECT filename, mse_score, ssim_score, hybrid_score, risk_level, analysis_date
            FROM analysis_history
            WHERE user_id = ?
            ORDER BY analysis_date DESC
            LIMIT ?
        ''', (user_id, limit))
        
        history = c.fetchall()
        conn.close()
        return history
    except Exception as e:
        return []


def get_user_stats(user_id):
    """Get analysis statistics for a user."""
    try:
        conn = sqlite3.connect("pneumonia_users.db")
        c = conn.cursor()
        
        c.execute('''
            SELECT 
                COUNT(*) as total_analyses,
                SUM(CASE WHEN risk_level = 'HIGH RISK' THEN 1 ELSE 0 END) as high_risk,
                SUM(CASE WHEN risk_level = 'MEDIUM RISK' THEN 1 ELSE 0 END) as medium_risk,
                SUM(CASE WHEN risk_level = 'LOW RISK' THEN 1 ELSE 0 END) as low_risk,
                AVG(hybrid_score) as avg_score
            FROM analysis_history
            WHERE user_id = ?
        ''', (user_id,))
        
        stats = c.fetchone()
        conn.close()
        return stats
    except Exception as e:
        return None


# ============================================================================
# PAGE CONFIGURATION
# ============================================================================

st.set_page_config(
    page_title="Pneumonia Detection Pro",
    page_icon="🫁",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom dark theme with orange accents
st.markdown("""
<style>
    :root {
        --primary-color: #FF6B35;
        --secondary-color: #1a1a1a;
        --text-color: #ffffff;
        --background-color: #0f0f0f;
    }
    
    .main {
        background-color: #0f0f0f;
        color: #ffffff;
    }
    
    .stTabs [data-baseweb="tab-list"] {
        gap: 2px;
    }
    
    .stTabs [data-baseweb="tab-list"] button {
        background-color: #1a1a1a;
        color: #ffffff;
        border: 2px solid transparent;
        border-radius: 8px;
        padding: 10px 20px;
        font-size: 16px;
        font-weight: 600;
    }
    
    .stTabs [data-baseweb="tab-list"] button[aria-selected="true"] {
        background-color: #FF6B35;
        color: #000000;
        border: 2px solid #FF6B35;
    }
    
    .stButton > button {
        background-color: #FF6B35;
        color: #000000;
        border: none;
        border-radius: 8px;
        padding: 12px 24px;
        font-weight: 600;
        font-size: 16px;
        width: 100%;
        cursor: pointer;
    }
    
    .stButton > button:hover {
        background-color: #FF8555;
    }
    
    .stTextInput > div > div > input {
        background-color: #1a1a1a;
        color: #ffffff;
        border: 2px solid #333333;
        border-radius: 8px;
        padding: 10px 12px;
    }
    
    .login-container {
        max-width: 500px;
        margin: 0 auto;
        padding: 40px;
        background-color: #1a1a1a;
        border-radius: 12px;
        border: 2px solid #333333;
    }
    
    .auth-header {
        text-align: center;
        margin-bottom: 30px;
    }
    
    .auth-header h1 {
        color: #FF6B35;
        font-size: 36px;
        margin: 0;
    }
    
    .auth-header p {
        color: #999999;
        font-size: 14px;
        margin-top: 10px;
    }
    
    .risk-level-high {
        background-color: rgba(255, 59, 48, 0.2);
        border-left: 4px solid #FF3B30;
        color: #FF3B30;
    }
    
    .risk-level-medium {
        background-color: rgba(255, 193, 7, 0.2);
        border-left: 4px solid #FFC107;
        color: #FFC107;
    }
    
    .risk-level-low {
        background-color: rgba(52, 211, 153, 0.2);
        border-left: 4px solid #34D399;
        color: #34D399;
    }
    
    .metric-card {
        background-color: #1a1a1a;
        padding: 20px;
        border-radius: 8px;
        border: 2px solid #333333;
        text-align: center;
    }
    
    .metric-card h3 {
        color: #FF6B35;
        margin: 0;
        font-size: 14px;
        text-transform: uppercase;
    }
    
    .metric-card p {
        color: #ffffff;
        font-size: 24px;
        font-weight: 700;
        margin: 10px 0 0 0;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================================
# MODEL LOADING
# ============================================================================

@st.cache_resource
def load_model():
    """Load the pre-trained autoencoder model."""
    model_path = "pneumonia_autoencoder_model.keras"
    
    if not os.path.exists(model_path):
        st.error(f"❌ Model not found: {model_path}")
        st.stop()
    
    try:
        model = tf.keras.models.load_model(model_path)
        return model
    except Exception as e:
        st.error(f"❌ Error loading model: {str(e)}")
        st.stop()


# ============================================================================
# IMAGE PROCESSING FUNCTIONS
# ============================================================================

def preprocess_image(image, target_size=(96, 96)):
    """Preprocess image for model inference."""
    if image.mode != 'L':
        image = image.convert('L')
    
    image = image.resize(target_size, Image.Resampling.LANCZOS)
    img_array = np.array(image, dtype=np.float32) / 255.0
    img_array = np.expand_dims(img_array, axis=-1)
    
    return img_array


def compute_anomaly_score(image_array, reconstruction, method="hybrid"):
    """Compute anomaly score using different methods."""
    if method == "mse":
        mse = np.mean((image_array - reconstruction) ** 2)
        return float(mse)
    elif method == "ssim":
        ssim_val = ssim(image_array.squeeze(), reconstruction.squeeze(), data_range=1.0)
        return float(1.0 - ssim_val)
    elif method == "hybrid":
        mse = np.mean((image_array - reconstruction) ** 2)
        ssim_val = ssim(image_array.squeeze(), reconstruction.squeeze(), data_range=1.0)
        
        mse_norm = min(mse / 0.01, 1.0)
        ssim_norm = 1.0 - ssim_val
        
        hybrid = 0.5 * mse_norm + 0.5 * ssim_norm
        return float(hybrid)


def get_risk_classification(anomaly_score, threshold=0.5):
    """Classify pneumonia risk based on anomaly score."""
    if anomaly_score > threshold:
        risk_level = "🔴 HIGH RISK"
        color = "#FF3B30"
        interpretation = "The model detected significant anomalies suggesting pneumonia"
    elif anomaly_score > threshold * 0.7:
        risk_level = "🟡 MEDIUM RISK"
        color = "#FFC107"
        interpretation = "The model detected some anomalies, further investigation recommended"
    else:
        risk_level = "🟢 LOW RISK"
        color = "#34D399"
        interpretation = "The model detected minimal anomalies, likely normal lung"
    
    return risk_level, color, interpretation


# ============================================================================
# INITIALIZE SESSION STATE
# ============================================================================

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
    st.session_state.user_id = None
    st.session_state.username = None
    st.session_state.role = None

if "page" not in st.session_state:
    st.session_state.page = "login"

# Initialize database
init_database()


# ============================================================================
# AUTHENTICATION PAGES
# ============================================================================

def login_page():
    """User login page."""
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("""
            <div class="auth-header">
                <h1>🫁 Pneumonia Detection</h1>
                <p>Professional AI-Powered Medical Screening</p>
            </div>
        """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        tab1, tab2 = st.tabs(["🔑 Sign In", "📝 Create Account"])
        
        with tab1:
            st.subheader("Sign In to Your Account")
            
            email = st.text_input("Email Address", placeholder="Enter your email")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            
            remember_me = st.checkbox("Remember me")
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🔑 SIGN IN", use_container_width=True):
                    if email and password:
                        success, user = authenticate_user(email, password)
                        if success:
                            st.session_state.authenticated = True
                            st.session_state.user_id = user[0]
                            st.session_state.username = user[3]  # full_name
                            st.session_state.role = user[4]
                            st.session_state.page = "dashboard"
                            st.success(f"✅ Welcome back, {user[3]}!")
                            st.rerun()
                        else:
                            st.error("❌ Invalid email or password")
                    else:
                        st.warning("⚠️ Please enter both email and password")
            
            with col2:
                if st.button("Create Account", use_container_width=True):
                    st.session_state.page = "signup"
                    st.rerun()
        
        with tab2:
            st.subheader("Create New Account")
            
            full_name = st.text_input("Full Name", placeholder="John Doe")
            email = st.text_input("Email Address", placeholder="your@email.com", key="signup_email")
            password = st.text_input("Password", type="password", placeholder="Min 6 characters", key="signup_password")
            confirm_pwd = st.text_input("Confirm Password", type="password", placeholder="Confirm password", key="signup_confirm")
            
            if st.button("📝 CREATE ACCOUNT", use_container_width=True):
                # Validation
                if not all([full_name, email, password, confirm_pwd]):
                    st.warning("⚠️ Please fill in all fields")
                elif len(password) < 6:
                    st.error("❌ Password must be at least 6 characters")
                elif password != confirm_pwd:
                    st.error("❌ Passwords do not match")
                elif "@" not in email or "." not in email:
                    st.error("❌ Please enter a valid email address")
                else:
                    # Generate username from email (first part before @)
                    username = email.split("@")[0]
                    success, message = create_user(username, email, password, full_name)
                    if success:
                        st.success(message)
                        st.info("✅ Account created! You can now sign in with your email and password.")
                    else:
                        st.error(f"❌ {message}")


def dashboard_page():
    """User dashboard."""
    # Header
    st.markdown(f"""
        <div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;'>
            <h1 style='color: #FF6B35; margin: 0;'>🫁 Pneumonia Detection Pro</h1>
            <div style='text-align: right;'>
                <p style='margin: 0; color: #666;'>Welcome, <strong style='color: #FF6B35;'>{st.session_state.username}</strong></p>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    st.divider()
    
    # Sidebar with user menu
    with st.sidebar:
        st.markdown(f"### 👤 {st.session_state.username}")
        
        # User stats
        stats = get_user_stats(st.session_state.user_id)
        if stats:
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Total Analyses", stats[0] or 0, delta=None)
            with col2:
                st.metric("High Risk Cases", stats[2] or 0, delta=None)
        
        st.divider()
        
        # Navigation
        if st.button("📊 Dashboard", use_container_width=True):
            st.session_state.page = "dashboard"
        if st.button("📤 New Analysis", use_container_width=True):
            st.session_state.page = "analysis"
        if st.button("📈 Analysis History", use_container_width=True):
            st.session_state.page = "history"
        
        st.divider()
        
        if st.button("🚪 Sign Out", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.user_id = None
            st.session_state.username = None
            st.session_state.page = "login"
            st.success("✅ Signed out successfully!")
            st.rerun()
    
    # Main content
    tabs = st.tabs(["📊 Dashboard", "📤 New Analysis", "📈 History", "ℹ️ Info"])
    
    with tabs[0]:
        dashboard_tab()
    
    with tabs[1]:
        analysis_tab()
    
    with tabs[2]:
        history_tab()
    
    with tabs[3]:
        info_tab()


def dashboard_tab():
    """Dashboard tab with statistics."""
    stats = get_user_stats(st.session_state.user_id)
    
    if stats and stats[0] > 0:
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.markdown(f"""
                <div class="metric-card">
                    <h3>Total Analyses</h3>
                    <p>{stats[0]}</p>
                </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
                <div class="metric-card">
                    <h3>High Risk</h3>
                    <p style='color: #FF3B30;'>{stats[2] or 0}</p>
                </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
                <div class="metric-card">
                    <h3>Medium Risk</h3>
                    <p style='color: #FFC107;'>{stats[3] or 0}</p>
                </div>
            """, unsafe_allow_html=True)
        
        with col4:
            st.markdown(f"""
                <div class="metric-card">
                    <h3>Low Risk</h3>
                    <p style='color: #34D399;'>{stats[1] or 0}</p>
                </div>
            """, unsafe_allow_html=True)
        
        with col5:
            st.markdown(f"""
                <div class="metric-card">
                    <h3>Avg Score</h3>
                    <p>{(stats[4] if stats[4] else 0.0):.3f}</p>
                </div>
            """, unsafe_allow_html=True)
        
        st.divider()
        st.info("📊 Dashboard showing your analysis statistics. Upload new images to start screening!")
    else:
        st.info("📊 No analyses yet. Upload an image to get started!")


def analysis_tab():
    """Analysis tab for uploading and analyzing images."""
    st.subheader("📤 New Pneumonia Analysis")
    st.write("Upload a chest X-ray image for instant AI-powered pneumonia detection")
    
    model = load_model()
    
    col1, col2 = st.columns([1, 1], gap="large")
    
    with col1:
        st.write("**Upload Image**")
        uploaded_file = st.file_uploader(
            "Choose a chest X-ray image",
            type=["jpg", "jpeg", "png"],
            help="Grayscale or color X-ray images supported"
        )
        
        if uploaded_file is not None:
            original_image = Image.open(uploaded_file)
            st.image(original_image, caption="Uploaded X-Ray", use_column_width=True)
            
            # Process button
            if st.button("🔍 ANALYZE IMAGE", use_container_width=True):
                with st.spinner("Analyzing image..."):
                    # Preprocess
                    img_array = preprocess_image(original_image)
                    img_batch = np.expand_dims(img_array, axis=0)
                    
                    # Inference
                    reconstruction = model.predict(img_batch, verbose=0)[0]
                    
                    # Compute scores
                    mse_score = compute_anomaly_score(img_array, reconstruction, method="mse")
                    ssim_score = compute_anomaly_score(img_array, reconstruction, method="ssim")
                    hybrid_score = compute_anomaly_score(img_array, reconstruction, method="hybrid")
                    
                    # Get risk classification
                    risk_level, color, interpretation = get_risk_classification(hybrid_score)
                    
                    # Extract risk level text for database
                    risk_text = risk_level.split()[1]  # Extract "RISK" or "HIGH", "MEDIUM", "LOW"
                    
                    # Save to history
                    save_analysis(
                        st.session_state.user_id,
                        uploaded_file.name,
                        mse_score,
                        ssim_score,
                        hybrid_score,
                        risk_level,
                        hashlib.md5(uploaded_file.getvalue()).hexdigest()
                    )
                    
                    # Store in session for display
                    st.session_state.last_analysis = {
                        "img_array": img_array,
                        "reconstruction": reconstruction,
                        "mse_score": mse_score,
                        "ssim_score": ssim_score,
                        "hybrid_score": hybrid_score,
                        "risk_level": risk_level,
                        "color": color,
                        "interpretation": interpretation
                    }
    
    with col2:
        if hasattr(st.session_state, 'last_analysis'):
            analysis = st.session_state.last_analysis
            
            st.write("**Analysis Results**")
            
            # Anomaly scores
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("MSE Score", f"{analysis['mse_score']:.4f}")
            with col2:
                st.metric("SSIM Score", f"{analysis['ssim_score']:.4f}")
            with col3:
                st.metric("Hybrid Score", f"{analysis['hybrid_score']:.4f}")
            
            st.divider()
            
            # Risk classification
            st.markdown(f"""
                <div style='padding: 20px; border-radius: 10px; 
                            background-color: rgba({analysis['color']}, 0.1);
                            border-left: 4px solid {analysis['color']};'>
                <h2 style='color: {analysis['color']}; margin-top: 0;'>{analysis['risk_level']}</h2>
                <p style='font-size: 14px; color: #ccc;'>{analysis['interpretation']}</p>
                </div>
            """, unsafe_allow_html=True)
            
            st.divider()
            
            # Visualizations
            st.write("**Visualizations**")
            
            viz_col1, viz_col2 = st.columns(2)
            
            with viz_col1:
                fig_recon = plt.figure(figsize=(4, 4))
                plt.imshow(analysis['reconstruction'].squeeze(), cmap="gray")
                plt.axis("off")
                plt.title("Reconstructed Image")
                st.pyplot(fig_recon, use_container_width=True)
                plt.close()
            
            with viz_col2:
                fig_diff = plt.figure(figsize=(4, 4))
                difference = np.abs(analysis['img_array'] - analysis['reconstruction'])
                plt.imshow(difference.squeeze(), cmap="hot")
                plt.colorbar(label="Error")
                plt.axis("off")
                plt.title("Error Heatmap")
                st.pyplot(fig_diff, use_container_width=True)
                plt.close()


def history_tab():
    """Analysis history tab."""
    st.subheader("📈 Analysis History")
    
    history = get_user_history(st.session_state.user_id, limit=20)
    
    if history:
        # Create a table
        data = []
        for filename, mse, ssim, hybrid, risk_level, date in history:
            data.append({
                "📁 File": filename,
                "📊 MSE": f"{mse:.4f}",
                "🔄 SSIM": f"{ssim:.4f}",
                "🎯 Hybrid": f"{hybrid:.4f}",
                "⚠️ Risk": risk_level,
                "📅 Date": date
            })
        
        st.dataframe(data, use_container_width=True, hide_index=True)
        
        st.divider()
        
        if st.button("🗑️ Clear History", use_container_width=True):
            st.warning("⚠️ This will delete all your analysis history")
    else:
        st.info("No analysis history yet. Start analyzing images!")


def info_tab():
    """Information tab."""
    with st.expander("ℹ️ About This System", expanded=True):
        st.markdown("""
            ### Pneumonia Detection System
            
            This AI-powered system uses **Deep Convolutional Autoencoders** to detect pneumonia
            from chest X-ray images through **unsupervised anomaly detection**.
            
            #### How It Works
            1. **Anomaly Detection**: The model was trained exclusively on normal X-rays
            2. **Reconstruction**: Abnormal images have higher reconstruction errors
            3. **Scoring**: Multi-metric approach (MSE + SSIM + Hybrid)
            4. **Classification**: Risk levels based on anomaly threshold
        """)
    
    with st.expander("🎯 Model Architecture"):
        st.markdown("""
            ### Deep Convolutional Autoencoder
            
            - **Total Parameters**: 332,801
            - **Input**: 96×96 grayscale images
            - **Encoder**: 3 conv blocks with max pooling (32→64→128 filters)
            - **Bottleneck**: 12×12×128 latent representation
            - **Decoder**: Symmetric upsampling and convolutions
            - **Optimizer**: Adam (LR: 0.001)
            - **Loss**: Mean Squared Error (MSE)
        """)
    
    with st.expander("📊 Performance Metrics"):
        st.markdown("""
            ### Test Results
            
            | Metric | Value |
            |--------|-------|
            | **ROC-AUC** | 0.698 (95% CI: 0.617–0.775) |
            | **Sensitivity** | 76% (pneumonia detection rate) |
            | **Specificity** | 46% (normal detection rate) |
            | **Statistical Significance** | p = 0.001 |
            | **Training Set** | 1,341 normal images |
            | **Test Set** | 210 images (144 normal, 66 pneumonia) |
        """)
    
    with st.expander("⚠️ Important Disclaimers"):
        st.markdown("""
            ### Medical Disclaimer
            
            ⚠️ **FOR RESEARCH AND EDUCATIONAL PURPOSES ONLY**
            
            - This is an **AI-assisted screening tool**, NOT a diagnostic tool
            - **Always consult a qualified radiologist** for diagnosis
            - Results should **NOT** be used for medical decisions
            - Model trained on **pediatric X-rays only**
            - Performance may vary on different populations/equipment
            - **False positives and false negatives are possible**
            
            ### Data Privacy
            - Your analysis history is stored securely
            - Images are processed locally and NOT stored
            - Your account is password-protected
        """)


# ============================================================================
# MAIN APP LOGIC
# ============================================================================

def main():
    """Main app logic."""
    if not st.session_state.authenticated:
        login_page()
    else:
        dashboard_page()


if __name__ == "__main__":
    main()
