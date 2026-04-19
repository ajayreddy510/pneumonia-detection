"""
Streamlit Web App for Pneumonia Detection using Pre-trained Autoencoder
Upload a chest X-ray image and get instant pneumonia risk assessment.

Usage:
    streamlit run streamlit_app.py
"""

import os
import numpy as np
import tensorflow as tf
import streamlit as st
from PIL import Image
import matplotlib.pyplot as plt
from skimage.metrics import structural_similarity as ssim
from io import BytesIO


# Page configuration
st.set_page_config(
    page_title="Pneumonia Detection",
    page_icon="🫁",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom styling
st.markdown(
    """
    <style>
    .main {
        padding-top: 2rem;
    }
    .stTabs [data-baseweb="tab-list"] button {
        font-size: 18px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def load_model():
    """Load the pre-trained autoencoder model."""
    model_path = "pneumonia_autoencoder_model.keras"
    
    if not os.path.exists(model_path):
        st.error(
            f"❌ Model not found: {model_path}\n\n"
            "Please run 'python train_and_save_model.py' first to train and save the model."
        )
        st.stop()
    
    try:
        model = tf.keras.models.load_model(model_path)
        return model
    except Exception as e:
        st.error(f"❌ Error loading model: {str(e)}")
        st.stop()


def preprocess_image(image, target_size=(96, 96)):
    """Preprocess image for model inference."""
    # Convert to grayscale if needed
    if image.mode != 'L':
        image = image.convert('L')
    
    # Resize to target size
    image = image.resize(target_size, Image.Resampling.LANCZOS)
    
    # Convert to numpy array and normalize
    img_array = np.array(image, dtype=np.float32) / 255.0
    
    # Add channel dimension
    img_array = np.expand_dims(img_array, axis=-1)
    
    return img_array


def compute_anomaly_score(image_array, reconstruction, method="mse"):
    """Compute anomaly score using MSE or hybrid approach."""
    if method == "mse":
        mse = np.mean((image_array - reconstruction) ** 2)
        return float(mse)
    elif method == "ssim":
        ssim_val = ssim(image_array.squeeze(), reconstruction.squeeze(), data_range=1.0)
        return float(1.0 - ssim_val)
    elif method == "hybrid":
        mse = np.mean((image_array - reconstruction) ** 2)
        ssim_val = ssim(image_array.squeeze(), reconstruction.squeeze(), data_range=1.0)
        
        # Normalize both (simple scaling)
        mse_norm = min(mse / 0.01, 1.0)  # Cap at 0.01
        ssim_norm = 1.0 - ssim_val
        
        hybrid = 0.5 * mse_norm + 0.5 * ssim_norm
        return float(hybrid)


def get_risk_classification(anomaly_score, threshold=0.5):
    """Classify pneumonia risk based on anomaly score."""
    if anomaly_score > threshold:
        risk_level = "🔴 HIGH RISK"
        color = "#ff6b6b"
        interpretation = "The model detected significant anomalies suggesting pneumonia"
    elif anomaly_score > threshold * 0.7:
        risk_level = "🟡 MEDIUM RISK"
        color = "#ffd93d"
        interpretation = "The model detected some anomalies, further investigation recommended"
    else:
        risk_level = "🟢 LOW RISK"
        color = "#6bcf7f"
        interpretation = "The model detected minimal anomalies, likely normal lung"
    
    return risk_level, color, interpretation


def main():
    # Title
    st.markdown(
        """
        <h1 style="text-align: center; color: #1f77b4;">
        🫁 Pneumonia Detection System
        </h1>
        <p style="text-align: center; color: #666;">
        Upload a chest X-ray image for instant AI-powered pneumonia risk assessment
        </p>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    # Load model
    with st.spinner("Loading pre-trained model..."):
        model = load_model()
    
    st.success("✅ Model loaded successfully!")
    st.divider()

    # Main interface
    col1, col2 = st.columns(2, gap="large")

    with col1:
        st.subheader("📤 Upload Chest X-Ray")
        
        uploaded_file = st.file_uploader(
            "Choose a chest X-ray image (JPG, PNG)",
            type=["jpg", "jpeg", "png"],
            help="Grayscale or color images are supported"
        )

        if uploaded_file is not None:
            st.write("---")
            st.subheader("Original Image")
            
            # Display original image
            original_image = Image.open(uploaded_file)
            st.image(original_image, caption="Uploaded Chest X-Ray", use_column_width=True)
            
            # Preprocess
            img_array = preprocess_image(original_image)
            
            # Add batch dimension
            img_batch = np.expand_dims(img_array, axis=0)
            
            # Get reconstruction
            st.write("🔄 Processing image...")
            reconstruction = model.predict(img_batch, verbose=0)
            reconstruction = reconstruction[0]
            
            # Compute anomaly scores
            mse_score = compute_anomaly_score(img_array, reconstruction, method="mse")
            ssim_score = compute_anomaly_score(img_array, reconstruction, method="ssim")
            hybrid_score = compute_anomaly_score(img_array, reconstruction, method="hybrid")
            
            # Display reconstructed image
            st.subheader("🔧 Reconstructed Image")
            fig_recon = plt.figure(figsize=(4, 4))
            plt.imshow(reconstruction.squeeze(), cmap="gray")
            plt.axis("off")
            plt.title("Model Reconstruction")
            st.pyplot(fig_recon, use_container_width=True)
            plt.close()

    with col2:
        if uploaded_file is not None:
            st.subheader("📊 Analysis Results")
            
            # Display anomaly scores
            st.write("### Anomaly Scores")
            
            metrics_col1, metrics_col2, metrics_col3 = st.columns(3)
            
            with metrics_col1:
                st.metric(label="MSE Score", value=f"{mse_score:.4f}")
            
            with metrics_col2:
                st.metric(label="SSIM Score", value=f"{ssim_score:.4f}")
            
            with metrics_col3:
                st.metric(label="Hybrid Score", value=f"{hybrid_score:.4f}")
            
            st.write("---")
            
            # Risk classification
            risk_level, color, interpretation = get_risk_classification(
                hybrid_score, 
                threshold=0.5
            )
            
            st.markdown(
                f"""
                <div style='padding: 20px; border-radius: 10px; 
                            background-color: {color}; opacity: 0.2; text-align: center;'>
                <h2>{risk_level}</h2>
                <p style='font-size: 14px; color: #333;'>{interpretation}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            
            st.write("---")
            
            # Difference visualization
            st.subheader("🔍 Reconstruction Difference")
            difference = np.abs(img_array - reconstruction)
            
            fig_diff = plt.figure(figsize=(4, 4))
            plt.imshow(difference.squeeze(), cmap="hot")
            plt.colorbar(label="Absolute Error")
            plt.axis("off")
            plt.title("Error Heatmap (Brighter = More Anomalous)")
            st.pyplot(fig_diff, use_container_width=True)
            plt.close()

    st.divider()

    # Information section
    with st.expander("ℹ️ How This Works"):
        st.markdown(
            """
            ### Model Architecture
            - **Type**: Deep Convolutional Autoencoder
            - **Training**: Trained exclusively on normal chest X-rays
            - **Approach**: Unsupervised anomaly detection
            
            ### Anomaly Scoring
            The system uses three metrics:
            1. **MSE (Mean Squared Error)**: Pixel-wise reconstruction error
            2. **SSIM**: Structural Similarity Index (preserves structure)
            3. **Hybrid**: 50/50 combination of normalized MSE and SSIM
            
            ### Interpretation
            - **MSE Score**: Higher = more pixel differences
            - **SSIM Score**: Higher = structure differs more
            - **Hybrid Score**: Combined metric (0-1 scale, 0.5 = decision threshold)
            
            ### Limitations
            ⚠️ This is an **AI-assisted screening tool**, not a diagnostic tool.
            
            - Always consult a qualified radiologist for diagnosis
            - Model trained on pediatric chest X-rays only
            - Performance may vary on other populations
            - False positives/negatives possible
            
            ### Performance Metrics
            - **ROC-AUC**: 0.698 (95% CI: 0.617–0.775)
            - **Pneumonia Detection Rate**: 76%
            - **Trained on**: 1,341 normal images
            """
        )

    with st.expander("📚 Model Details"):
        st.markdown(
            """
            ### Architecture Summary
            ```
            Input: 96×96 grayscale image
            ↓
            Encoder (3 conv blocks with max pooling)
            ↓
            Bottleneck: 12×12×128 latent representation
            ↓
            Decoder (3 upsampling blocks)
            ↓
            Output: 96×96 reconstructed image
            ```
            
            ### Training Configuration
            - **Optimizer**: Adam (lr=0.001)
            - **Loss**: Mean Squared Error (MSE)
            - **Epochs**: 10
            - **Batch Size**: 64
            - **Total Parameters**: 332,801
            
            ### Dataset
            - **Source**: Kernay et al. Pediatric Chest X-Ray Dataset
            - **Images**: 1,341 normal (training), 210 test samples
            - **Resolution**: 96×96 pixels, grayscale
            """
        )

    st.divider()

    # Footer
    st.markdown(
        """
        <p style='text-align: center; color: #999; font-size: 12px;'>
        🔬 Research Project | Pneumonia Detection using Deep Convolutional Autoencoders<br>
        ⚠️ For research and educational purposes only. Not for clinical diagnosis.
        </p>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
