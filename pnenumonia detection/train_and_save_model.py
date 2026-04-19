"""
Train and save the pneumonia detection autoencoder model.
Run this ONCE to create a saved model for the web app.

Usage:
    python train_and_save_model.py
"""

import os
import numpy as np
import pickle
import tensorflow as tf
import kagglehub

from skimage.metrics import structural_similarity as ssim
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras import layers, models
from sklearn.metrics import roc_auc_score


IMG_SIZE = 96
BATCH_SIZE = 64
COLOR_MODE = "grayscale"
CHANNELS = 1
EPOCHS = 10
MAX_TRAIN_STEPS = 30
MAX_TEST_SAMPLES = 300


def main():
    print("=" * 80)
    print("PNEUMONIA DETECTION: MODEL TRAINING & SAVING")
    print("=" * 80)
    print()

    # Download dataset
    print("📥 Downloading dataset via kagglehub...")
    dataset_path = kagglehub.dataset_download("paultimothymooney/chest-xray-pneumonia")
    base_dir = os.path.join(dataset_path, "chest_xray")
    print(f"✅ Dataset ready at: {base_dir}")
    print()

    # Data preprocessing
    print("📊 Loading training data (normal images only)...")
    train_datagen = ImageDataGenerator(rescale=1.0 / 255)

    train_generator = train_datagen.flow_from_directory(
        os.path.join(base_dir, "train"),
        target_size=(IMG_SIZE, IMG_SIZE),
        batch_size=BATCH_SIZE,
        color_mode=COLOR_MODE,
        class_mode="input",
        classes=["NORMAL"],
        shuffle=True,
    )

    print("📊 Loading test data...")
    test_datagen = ImageDataGenerator(rescale=1.0 / 255)

    test_generator = test_datagen.flow_from_directory(
        os.path.join(base_dir, "test"),
        target_size=(IMG_SIZE, IMG_SIZE),
        batch_size=1,
        color_mode=COLOR_MODE,
        class_mode="binary",
        shuffle=False,
    )
    print(f"✅ Data loaded. Test samples: {len(test_generator)}")
    print()

    # Build model
    print("🧠 Building deep convolutional autoencoder...")
    input_img = layers.Input(shape=(IMG_SIZE, IMG_SIZE, CHANNELS))

    # Encoder
    x = layers.Conv2D(32, (3, 3), activation="relu", padding="same")(input_img)
    x = layers.MaxPooling2D((2, 2), padding="same")(x)

    x = layers.Conv2D(64, (3, 3), activation="relu", padding="same")(x)
    x = layers.MaxPooling2D((2, 2), padding="same")(x)

    x = layers.Conv2D(128, (3, 3), activation="relu", padding="same")(x)
    encoded = layers.MaxPooling2D((2, 2), padding="same")(x)

    # Decoder
    x = layers.Conv2D(128, (3, 3), activation="relu", padding="same")(encoded)
    x = layers.UpSampling2D((2, 2))(x)

    x = layers.Conv2D(64, (3, 3), activation="relu", padding="same")(x)
    x = layers.UpSampling2D((2, 2))(x)

    x = layers.Conv2D(32, (3, 3), activation="relu", padding="same")(x)
    x = layers.UpSampling2D((2, 2))(x)

    decoded = layers.Conv2D(CHANNELS, (3, 3), activation="sigmoid", padding="same")(x)

    autoencoder = models.Model(input_img, decoded)
    autoencoder.compile(optimizer="adam", loss="mse")

    print("✅ Model architecture:")
    autoencoder.summary()
    print()

    # Train
    print("🏋️ Training autoencoder...")
    history = autoencoder.fit(
        train_generator,
        epochs=EPOCHS,
        steps_per_epoch=min(len(train_generator), MAX_TRAIN_STEPS),
        verbose=1,
    )

    final_loss = history.history["loss"][-1]
    print(f"✅ Training complete. Final loss: {final_loss:.6f}")
    print()

    # Evaluate on test set
    print("📈 Evaluating on test set...")
    test_errors = []
    test_labels = []

    for i in range(min(len(test_generator), MAX_TEST_SAMPLES)):
        img, label = test_generator[i]
        reconstruction = autoencoder.predict(img, verbose=0)
        error = float(np.mean((img - reconstruction) ** 2))
        test_errors.append(error)
        test_labels.append(int(label[0]))

    test_errors = np.array(test_errors)
    test_labels = np.array(test_labels)

    test_auc = roc_auc_score(test_labels, test_errors)
    print(f"✅ Test ROC-AUC: {test_auc:.3f}")
    print()

    # Save model in .keras format (better compatibility)
    model_path = "pneumonia_autoencoder_model.keras"
    print(f"💾 Saving model to {model_path}...")
    autoencoder.save(model_path)
    print(f"✅ Model saved!")
    print()

    print("=" * 80)
    print("✨ MODEL TRAINING COMPLETE!")
    print("=" * 80)
    print()
    print("Next steps:")
    print("  1. Run the web app: streamlit run streamlit_app.py")
    print("  2. Open http://localhost:8501 in your browser")
    print("  3. Upload a chest X-ray image to get pneumonia detection results")
    print()


if __name__ == "__main__":
    main()
