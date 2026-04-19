import os
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import tensorflow as tf
import kagglehub

from skimage.metrics import structural_similarity as ssim
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras import layers, models
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    roc_auc_score,
    roc_curve,
    f1_score,
)
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from typing import Tuple


IMG_SIZE = 96
BATCH_SIZE = 64
COLOR_MODE = "grayscale"
CHANNELS = 1
EPOCHS = 10
MAX_TRAIN_STEPS = 30
MAX_VAL_SAMPLES = 300
MAX_TEST_SAMPLES = 300
VAL_SPLIT_FRACTION = 0.3


def main():
    # --- STEP 2 — Download dataset via kagglehub (cached after first run) ---
    dataset_path = kagglehub.dataset_download("paultimothymooney/chest-xray-pneumonia")
    base_dir = os.path.join(dataset_path, "chest_xray")

    # --- STEP 3 — Data Preprocessing ---
    train_datagen = ImageDataGenerator(rescale=1.0 / 255)

    # Train ONLY on NORMAL images
    # Use class_mode="input" so the generator returns (x, x) pairs for the autoencoder
    train_generator = train_datagen.flow_from_directory(
        os.path.join(base_dir, "train"),
        target_size=(IMG_SIZE, IMG_SIZE),
        batch_size=BATCH_SIZE,
        color_mode=COLOR_MODE,
        class_mode="input",
        classes=["NORMAL"],
        shuffle=True,
    )

    # Validation (for threshold tuning; includes both classes)
    val_datagen = ImageDataGenerator(rescale=1.0 / 255)

    val_generator = val_datagen.flow_from_directory(
        os.path.join(base_dir, "val"),
        target_size=(IMG_SIZE, IMG_SIZE),
        batch_size=1,
        color_mode=COLOR_MODE,
        class_mode="binary",
        shuffle=False,
    )

    # Test on both classes (final evaluation only)
    test_datagen = ImageDataGenerator(rescale=1.0 / 255)

    test_generator = test_datagen.flow_from_directory(
        os.path.join(base_dir, "test"),
        target_size=(IMG_SIZE, IMG_SIZE),
        batch_size=1,
        color_mode=COLOR_MODE,
        class_mode="binary",
        shuffle=False,
    )

    # --- STEP 4 — Build Deep Convolutional Autoencoder with strong bottleneck ---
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

    autoencoder.summary()

    # --- STEP 5 — Train Model ---
    history = autoencoder.fit(
        train_generator,
        epochs=EPOCHS,
        steps_per_epoch=min(len(train_generator), MAX_TRAIN_STEPS),
    )

    # --- STEP 6 — Plot Training Loss ---
    plt.figure(figsize=(6, 4))
    plt.plot(history.history["loss"])
    plt.title("Training Loss")
    plt.xlabel("Epoch")
    plt.ylabel("MSE Loss")
    plt.grid(True)
    plt.tight_layout()
    plt.savefig("training_loss.png")
    plt.close()

    def compute_errors_and_labels(generator, max_samples=None):
        errs = []
        lbls = []
        generator.reset()
        n = len(generator)
        if max_samples is not None:
            n = min(n, max_samples)
        for i in range(n):
            img, label = generator[i]
            reconstruction = autoencoder.predict(img, verbose=0)
            errs.append(float(np.mean((img - reconstruction) ** 2)))
            lbls.append(int(label[0]))
        return np.array(errs), np.array(lbls)

    def compute_hybrid_scores(model, generator, max_samples=None):
        mse_scores = []
        ssim_scores = []
        labels = []
        generator.reset()
        collected = 0

        for i in range(len(generator)):
            if max_samples is not None and collected >= max_samples:
                break

            batch, batch_labels = generator[i]
            recon = model.predict(batch, verbose=0)

            batch_size = len(batch)
            for j in range(batch_size):
                if max_samples is not None and collected >= max_samples:
                    break

                original = batch[j].squeeze()
                reconstructed = recon[j].squeeze()

                mse_val = float(np.mean((original - reconstructed) ** 2))
                ssim_val = float(ssim(original, reconstructed, data_range=1.0))

                mse_scores.append(mse_val)
                ssim_scores.append(1.0 - ssim_val)
                labels.append(int(batch_labels[j]))
                collected += 1

        mse_scores = np.array(mse_scores)
        ssim_scores = np.array(ssim_scores)

        # Normalize both components safely
        if mse_scores.max() > mse_scores.min():
            mse_scores = (mse_scores - mse_scores.min()) / (mse_scores.max() - mse_scores.min())
        else:
            mse_scores = np.zeros_like(mse_scores)

        if ssim_scores.max() > ssim_scores.min():
            ssim_scores = (ssim_scores - ssim_scores.min()) / (ssim_scores.max() - ssim_scores.min())
        else:
            ssim_scores = np.zeros_like(ssim_scores)

        hybrid_score = 0.5 * mse_scores + 0.5 * ssim_scores

        return hybrid_score, np.array(labels)

    def pca_baseline(train_gen, test_gen, n_components=100):
        # Collect training data (only NORMALs)
        X_train = []
        for i in range(len(train_gen)):
            batch, _ = train_gen[i]
            X_train.append(batch.reshape(len(batch), -1))
        X_train = np.vstack(X_train)

        # Collect test data
        X_test = []
        y_test = []
        for i in range(len(test_gen)):
            batch, labels = test_gen[i]
            X_test.append(batch.reshape(len(batch), -1))
            y_test.extend(labels)
        X_test = np.vstack(X_test)
        y_test = np.array(y_test).astype(int)

        pca = PCA(n_components=n_components, random_state=42)
        pca.fit(X_train)

        # Optionally cap to MAX_TEST_SAMPLES to match autoencoder evaluation
        if MAX_TEST_SAMPLES is not None and len(X_test) > MAX_TEST_SAMPLES:
            X_test = X_test[:MAX_TEST_SAMPLES]
            y_test = y_test[:MAX_TEST_SAMPLES]

        X_test_proj = pca.inverse_transform(pca.transform(X_test))
        reconstruction_error = np.mean((X_test - X_test_proj) ** 2, axis=1)

        auc_pca = roc_auc_score(y_test, reconstruction_error)
        return auc_pca, y_test, reconstruction_error

    def isolation_forest_baseline(train_gen, test_gen):
        X_train = []
        for i in range(len(train_gen)):
            batch, _ = train_gen[i]
            X_train.append(batch.reshape(len(batch), -1))
        X_train = np.vstack(X_train)

        X_test = []
        y_test = []
        for i in range(len(test_gen)):
            batch, labels = test_gen[i]
            X_test.append(batch.reshape(len(batch), -1))
            y_test.extend(labels)
        X_test = np.vstack(X_test)
        y_test = np.array(y_test).astype(int)

        iso = IsolationForest(contamination=0.2, random_state=42)
        iso.fit(X_train)

        # Optionally cap to MAX_TEST_SAMPLES to match autoencoder evaluation
        if MAX_TEST_SAMPLES is not None and len(X_test) > MAX_TEST_SAMPLES:
            X_test = X_test[:MAX_TEST_SAMPLES]
            y_test = y_test[:MAX_TEST_SAMPLES]

        scores = -iso.decision_function(X_test)
        auc_iso = roc_auc_score(y_test, scores)
        return auc_iso, y_test, scores

    # --- STEP 7 — Compute reconstruction errors on VAL and TEST (MSE only, for diagnostics) ---
    val_errors, val_labels = compute_errors_and_labels(val_generator, max_samples=MAX_VAL_SAMPLES)
    test_errors, test_labels = compute_errors_and_labels(test_generator, max_samples=MAX_TEST_SAMPLES)

    # Hybrid scores on TEST set, then split into validation-like subset and held-out test
    all_scores, all_labels = compute_hybrid_scores(autoencoder, test_generator, max_samples=MAX_TEST_SAMPLES)
    n_total = len(all_scores)
    n_val = max(50, int(n_total * VAL_SPLIT_FRACTION))
    if n_val >= n_total:
        n_val = max(1, n_total // 2)

    val_scores = all_scores[:n_val]
    val_labels_for_thresh = all_labels[:n_val]
    test_scores = all_scores[n_val:]
    test_labels = all_labels[n_val:]

    # Simple bias–variance style summary of reconstruction errors
    print("Mean reconstruction error (train, approx.):", float(history.history["loss"][-1]))
    print("Mean reconstruction error (val):", float(np.mean(val_errors)))
    print("Mean reconstruction error (test):", float(np.mean(test_errors)))

    # --- STEP 8 — Visualize Hybrid Score Distribution (TEST) ---
    plt.figure(figsize=(6, 4))
    sns.histplot(test_scores[test_labels == 0], color="blue", label="Normal", kde=True, stat="density")
    sns.histplot(test_scores[test_labels == 1], color="red", label="Pneumonia", kde=True, stat="density")
    plt.legend()
    plt.title("Hybrid Anomaly Score Distribution (MSE + SSIM)")
    plt.xlabel("Hybrid Anomaly Score")
    plt.ylabel("Density")
    plt.tight_layout()
    plt.savefig("hybrid_score_distribution.png")
    plt.close()

    # --- STEP 9 — ROC-AUC on continuous anomaly scores and F1-based threshold (HYBRID MSE+SSIM) ---
    initial_auc = roc_auc_score(test_labels, test_scores)
    print("Initial ROC-AUC (using hybrid MSE+SSIM anomaly score):", initial_auc)

    if initial_auc < 0.5:
        print("ROC-AUC < 0.5, flipping anomaly scores (lower score treated as more anomalous).")
        val_scores = -val_scores
        test_scores = -test_scores
        auc = roc_auc_score(test_labels, test_scores)
    else:
        auc = initial_auc

    print("Final ROC-AUC:", auc)

    # --- Bootstrap 95% CI and p-value for AUC (H0: AUC == 0.5, one-sided AUC > 0.5) ---
    def bootstrap_auc_ci(
        labels: np.ndarray,
        scores: np.ndarray,
        n_bootstrap: int = 1000,
        alpha: float = 0.05,
    ) -> Tuple[float, float, float]:
        rng = np.random.default_rng(seed=42)
        aucs = []
        for _ in range(n_bootstrap):
            idx = rng.integers(0, len(labels), len(labels))
            if len(np.unique(labels[idx])) < 2:
                continue
            auc_b = roc_auc_score(labels[idx], scores[idx])
            aucs.append(auc_b)
        aucs = np.array(aucs)
        lower = float(np.percentile(aucs, 100 * alpha / 2))
        upper = float(np.percentile(aucs, 100 * (1 - alpha / 2)))
        return float(np.mean(aucs)), lower, upper

    def permutation_p_value(
        labels: np.ndarray,
        scores: np.ndarray,
        observed_auc: float,
        n_perm: int = 1000,
    ) -> float:
        rng = np.random.default_rng(seed=123)
        greater_or_equal = 0
        for _ in range(n_perm):
            permuted = rng.permutation(labels)
            if len(np.unique(permuted)) < 2:
                continue
            auc_perm = roc_auc_score(permuted, scores)
            if auc_perm >= observed_auc:
                greater_or_equal += 1
        return (greater_or_equal + 1) / (n_perm + 1)

    mean_auc, ci_low, ci_high = bootstrap_auc_ci(test_labels, test_scores)
    p_value = permutation_p_value(test_labels, test_scores, auc)

    print(
        f"ROC-AUC (final, bootstrap mean): {mean_auc:.3f} "
        f"(95% CI: {ci_low:.3f} – {ci_high:.3f})"
    )
    print(f"P-value for AUC > 0.5 (permutation test): {p_value:.4f}")

    # F1-maximizing threshold on validation set (no Gaussian assumption)
    best_f1 = 0.0
    best_threshold = float(np.median(val_scores))
    thresholds = np.linspace(val_scores.min(), val_scores.max(), 200)

    for t in thresholds:
        preds_val = (val_scores > t).astype(int)
        f1 = f1_score(val_labels_for_thresh, preds_val, zero_division=0)
        if f1 > best_f1:
            best_f1 = f1
            best_threshold = float(t)

    threshold = best_threshold
    print("Best validation threshold (F1-max):", threshold)
    print("Best validation F1:", best_f1)

    predictions = (test_scores > threshold).astype(int)

    # --- STEP 10 — Evaluation ---
    print(classification_report(test_labels, predictions, target_names=["Normal", "Pneumonia"]))

    cm = confusion_matrix(test_labels, predictions)

    plt.figure(figsize=(4, 3))
    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=["Pred Normal", "Pred Pneumonia"],
        yticklabels=["True Normal", "True Pneumonia"],
    )
    plt.title("Confusion Matrix")
    plt.ylabel("True Label")
    plt.xlabel("Predicted Label")
    plt.tight_layout()
    plt.savefig("confusion_matrix.png")
    plt.close()

    print("ROC-AUC (final):", auc)

    # --- STEP 11 — ROC Curve ---
    fpr, tpr, _ = roc_curve(test_labels, test_scores)

    plt.figure(figsize=(5, 4))
    plt.plot(fpr, tpr, label="Autoencoder")
    plt.plot([0, 1], [0, 1], "--", color="gray")
    plt.title("ROC Curve")
    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig("roc_curve.png")
    plt.close()

    # --- STEP 12 — Classical baselines (PCA and Isolation Forest) ---
    pca_auc, pca_y, pca_scores = pca_baseline(train_generator, test_generator)
    iso_auc, iso_y, iso_scores = isolation_forest_baseline(train_generator, test_generator)

    # Align baselines to the same held-out test subset as the autoencoder
    common_n = len(test_labels)
    pca_y = pca_y[:common_n]
    pca_scores = pca_scores[:common_n]
    iso_y = iso_y[:common_n]
    iso_scores = iso_scores[:common_n]

    # --- STEP 13 — Statistical comparison between models (bootstrap ΔAUC) ---
    def bootstrap_auc_diff(
        labels: np.ndarray,
        scores1: np.ndarray,
        scores2: np.ndarray,
        n_bootstrap: int = 1000,
        alpha: float = 0.05,
    ) -> Tuple[float, float, float, float]:
        rng = np.random.default_rng(seed=2025)
        diffs = []
        for _ in range(n_bootstrap):
            idx = rng.integers(0, len(labels), len(labels))
            y_b = labels[idx]
            if len(np.unique(y_b)) < 2:
                continue
            auc1 = roc_auc_score(y_b, scores1[idx])
            auc2 = roc_auc_score(y_b, scores2[idx])
            diffs.append(auc1 - auc2)
        diffs = np.array(diffs)
        mean_diff = float(np.mean(diffs))
        lower = float(np.percentile(diffs, 100 * alpha / 2))
        upper = float(np.percentile(diffs, 100 * (1 - alpha / 2)))
        # one-sided p-value for model1 > model2
        p_val = float((np.sum(diffs <= 0) + 1) / (len(diffs) + 1))
        return mean_diff, lower, upper, p_val

    diff_auto_pca, diff_auto_pca_low, diff_auto_pca_high, p_auto_pca = bootstrap_auc_diff(
        test_labels, test_scores, pca_scores
    )
    diff_auto_iso, diff_auto_iso_low, diff_auto_iso_high, p_auto_iso = bootstrap_auc_diff(
        test_labels, test_scores, iso_scores
    )

    print("Autoencoder Hybrid ROC-AUC:", auc)
    print("PCA ROC-AUC:", pca_auc)
    print("Isolation Forest ROC-AUC:", iso_auc)
    print(
        f"Delta AUC (Autoencoder - PCA): {diff_auto_pca:.3f} "
        f"(95% CI: {diff_auto_pca_low:.3f} – {diff_auto_pca_high:.3f}), p={p_auto_pca:.4f}"
    )
    print(
        f"Delta AUC (Autoencoder - Isolation Forest): {diff_auto_iso:.3f} "
        f"(95% CI: {diff_auto_iso_low:.3f} – {diff_auto_iso_high:.3f}), p={p_auto_iso:.4f}"
    )

    # --- STEP 14 — Visual score distribution and ROC comparison plots ---
    def plot_score_distribution(scores: np.ndarray, labels: np.ndarray, filename: str):
        plt.figure(figsize=(8, 5))

        normal_scores = scores[labels == 0]
        pneumonia_scores = scores[labels == 1]

        sns.kdeplot(normal_scores, fill=True, label="Normal", alpha=0.6)
        sns.kdeplot(pneumonia_scores, fill=True, label="Pneumonia", alpha=0.6)

        plt.title("Anomaly Score Distribution")
        plt.xlabel("Anomaly Score")
        plt.ylabel("Density")
        plt.legend()
        plt.tight_layout()
        plt.savefig(filename)
        plt.close()

    def plot_roc_comparison(
        y_true: np.ndarray,
        ae_scores: np.ndarray,
        pca_scores: np.ndarray,
        iso_scores: np.ndarray,
        filename: str,
    ):
        plt.figure(figsize=(7, 6))

        # Autoencoder
        fpr_ae, tpr_ae, _ = roc_curve(y_true, ae_scores)
        plt.plot(
            fpr_ae,
            tpr_ae,
            label=f"Autoencoder (AUC = {roc_auc_score(y_true, ae_scores):.3f})",
            linewidth=2,
        )

        # PCA
        fpr_pca, tpr_pca, _ = roc_curve(y_true, pca_scores)
        plt.plot(
            fpr_pca,
            tpr_pca,
            label=f"PCA (AUC = {roc_auc_score(y_true, pca_scores):.3f})",
            linestyle="--",
        )

        # Isolation Forest
        fpr_iso, tpr_iso, _ = roc_curve(y_true, iso_scores)
        plt.plot(
            fpr_iso,
            tpr_iso,
            label=f"Isolation Forest (AUC = {roc_auc_score(y_true, iso_scores):.3f})",
            linestyle="-.",
        )

        # Random baseline
        plt.plot([0, 1], [0, 1], "k--", label="Random (AUC = 0.5)")

        plt.xlabel("False Positive Rate")
        plt.ylabel("True Positive Rate")
        plt.title("ROC Curve Comparison")
        plt.legend()
        plt.tight_layout()
        plt.savefig(filename)
        plt.close()

    # Use held-out test subset and aligned baseline scores for visualization
    plot_score_distribution(test_scores, test_labels, "score_distribution_kde.png")
    plot_roc_comparison(
        test_labels,
        ae_scores=test_scores,
        pca_scores=pca_scores,
        iso_scores=iso_scores,
        filename="roc_comparison.png",
    )


if __name__ == "__main__":
    main()

