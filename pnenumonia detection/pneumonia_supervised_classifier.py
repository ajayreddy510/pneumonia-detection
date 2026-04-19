import json
import os
from pathlib import Path

import kagglehub
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
import tensorflow as tf
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
    roc_auc_score,
    roc_curve,
)


SEED = 42
IMG_SIZE = 160
BATCH_SIZE = 32
HEAD_EPOCHS = 5
FINE_TUNE_EPOCHS = 3
LEARNING_RATE = 1e-3
FINE_TUNE_LR = 1e-5


def count_images(directory: str, class_names: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for class_name in class_names:
        class_dir = Path(directory) / class_name
        counts[class_name] = len([p for p in class_dir.glob("*") if p.is_file()])
    return counts


def compute_class_weights(class_counts: dict[str, int], class_names: list[str]) -> dict[int, float]:
    total = float(sum(class_counts.values()))
    n_classes = float(len(class_names))
    weights: dict[int, float] = {}
    for idx, class_name in enumerate(class_names):
        count = float(class_counts[class_name])
        # Balanced weight: total / (classes * class_count)
        weights[idx] = total / (n_classes * count) if count > 0 else 1.0
    return weights


def load_datasets(base_dir: str):
    train_dir = os.path.join(base_dir, "train")
    val_dir = os.path.join(base_dir, "val")
    test_dir = os.path.join(base_dir, "test")

    train_ds = tf.keras.utils.image_dataset_from_directory(
        train_dir,
        labels="inferred",
        label_mode="binary",
        color_mode="rgb",
        image_size=(IMG_SIZE, IMG_SIZE),
        batch_size=BATCH_SIZE,
        shuffle=True,
        seed=SEED,
    )

    class_names = train_ds.class_names

    val_ds = tf.keras.utils.image_dataset_from_directory(
        val_dir,
        labels="inferred",
        label_mode="binary",
        color_mode="rgb",
        image_size=(IMG_SIZE, IMG_SIZE),
        batch_size=BATCH_SIZE,
        shuffle=False,
    )

    test_ds = tf.keras.utils.image_dataset_from_directory(
        test_dir,
        labels="inferred",
        label_mode="binary",
        color_mode="rgb",
        image_size=(IMG_SIZE, IMG_SIZE),
        batch_size=BATCH_SIZE,
        shuffle=False,
    )

    autotune = tf.data.AUTOTUNE
    train_ds = train_ds.prefetch(autotune)
    val_ds = val_ds.prefetch(autotune)
    test_ds = test_ds.prefetch(autotune)

    return train_ds, val_ds, test_ds, class_names, train_dir


def build_model():
    try:
        base_model = tf.keras.applications.MobileNetV2(
            input_shape=(IMG_SIZE, IMG_SIZE, 3), include_top=False, weights="imagenet"
        )
        print("Loaded ImageNet pretrained weights for MobileNetV2.")
    except Exception as exc:  # pragma: no cover
        print(f"Could not load ImageNet weights ({exc}). Falling back to random init.")
        base_model = tf.keras.applications.MobileNetV2(
            input_shape=(IMG_SIZE, IMG_SIZE, 3), include_top=False, weights=None
        )

    base_model.trainable = False

    data_aug = tf.keras.Sequential(
        [
            tf.keras.layers.RandomFlip("horizontal"),
            tf.keras.layers.RandomRotation(0.06),
            tf.keras.layers.RandomZoom(0.08),
        ],
        name="augmentation",
    )

    inputs = tf.keras.Input(shape=(IMG_SIZE, IMG_SIZE, 3))
    x = data_aug(inputs)
    x = tf.keras.applications.mobilenet_v2.preprocess_input(x)
    x = base_model(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.3)(x)
    outputs = tf.keras.layers.Dense(1, activation="sigmoid")(x)

    model = tf.keras.Model(inputs, outputs)
    return model, base_model


def best_threshold_for_accuracy(y_true: np.ndarray, y_prob: np.ndarray) -> tuple[float, float]:
    thresholds = np.linspace(0.1, 0.9, 161)
    best_t = 0.5
    best_acc = -1.0
    for t in thresholds:
        y_pred = (y_prob >= t).astype(int)
        acc = accuracy_score(y_true, y_pred)
        if acc > best_acc:
            best_acc = acc
            best_t = float(t)
    return best_t, float(best_acc)


def collect_predictions(model, dataset):
    y_true = []
    y_prob = []
    for images, labels in dataset:
        probs = model.predict(images, verbose=0).ravel()
        y_prob.extend(probs.tolist())
        y_true.extend(labels.numpy().astype(int).ravel().tolist())
    return np.array(y_true), np.array(y_prob)


def plot_training(history):
    plt.figure(figsize=(7, 4))
    plt.plot(history.history["accuracy"], label="Train Accuracy")
    plt.plot(history.history["val_accuracy"], label="Validation Accuracy")
    plt.title("Training vs Validation Accuracy")
    plt.xlabel("Epoch")
    plt.ylabel("Accuracy")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig("supervised_train_val_accuracy.png")
    plt.close()

    plt.figure(figsize=(7, 4))
    plt.plot(history.history["loss"], label="Train Loss")
    plt.plot(history.history["val_loss"], label="Validation Loss")
    plt.title("Training vs Validation Loss")
    plt.xlabel("Epoch")
    plt.ylabel("Loss")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig("supervised_train_val_loss.png")
    plt.close()


def main():
    tf.random.set_seed(SEED)
    np.random.seed(SEED)

    dataset_path = kagglehub.dataset_download("paultimothymooney/chest-xray-pneumonia")
    base_dir = os.path.join(dataset_path, "chest_xray")

    train_ds, val_ds, test_ds, class_names, train_dir = load_datasets(base_dir)
    class_counts = count_images(train_dir, class_names)
    class_weights = compute_class_weights(class_counts, class_names)

    print(f"Class names: {class_names}")
    print(f"Training class counts: {class_counts}")
    print(f"Class weights: {class_weights}")

    model, base_model = build_model()
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=LEARNING_RATE),
        loss="binary_crossentropy",
        metrics=["accuracy", tf.keras.metrics.AUC(name="auc")],
    )

    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_accuracy", mode="max", patience=2, restore_best_weights=True
        )
    ]

    history_head = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=HEAD_EPOCHS,
        class_weight=class_weights,
        callbacks=callbacks,
        verbose=1,
    )

    # Fine-tune final part of base model for improved adaptation.
    base_model.trainable = True
    for layer in base_model.layers[:-40]:
        layer.trainable = False

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=FINE_TUNE_LR),
        loss="binary_crossentropy",
        metrics=["accuracy", tf.keras.metrics.AUC(name="auc")],
    )

    history_ft = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=FINE_TUNE_EPOCHS,
        class_weight=class_weights,
        callbacks=callbacks,
        verbose=1,
    )

    # Merge histories for a single report curve.
    merged_history = {
        "accuracy": history_head.history["accuracy"] + history_ft.history["accuracy"],
        "val_accuracy": history_head.history["val_accuracy"] + history_ft.history["val_accuracy"],
        "loss": history_head.history["loss"] + history_ft.history["loss"],
        "val_loss": history_head.history["val_loss"] + history_ft.history["val_loss"],
    }
    plot_training(type("HistoryObj", (), {"history": merged_history})())

    y_val_true, y_val_prob = collect_predictions(model, val_ds)
    threshold, val_best_acc = best_threshold_for_accuracy(y_val_true, y_val_prob)
    print(f"Best validation threshold for accuracy: {threshold:.3f}")
    print(f"Validation accuracy at best threshold: {val_best_acc:.4f}")

    y_test_true, y_test_prob = collect_predictions(model, test_ds)
    y_test_pred = (y_test_prob >= threshold).astype(int)

    acc = accuracy_score(y_test_true, y_test_pred)
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test_true, y_test_pred, average="binary", zero_division=0
    )
    auc = roc_auc_score(y_test_true, y_test_prob)

    print("\nFINAL RESULTS (Supervised Classifier)")
    print(f"Accuracy: {acc:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall: {recall:.4f}")
    print(f"F1 Score: {f1:.4f}")
    print(f"AUC Score: {auc:.4f}")

    print("\nClassification Report:")
    print(classification_report(y_test_true, y_test_pred, target_names=class_names, zero_division=0))

    cm = confusion_matrix(y_test_true, y_test_pred)
    plt.figure(figsize=(5, 4))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", xticklabels=class_names, yticklabels=class_names)
    plt.title("Confusion Matrix (Supervised)")
    plt.xlabel("Predicted")
    plt.ylabel("True")
    plt.tight_layout()
    plt.savefig("supervised_confusion_matrix.png")
    plt.close()

    fpr, tpr, _ = roc_curve(y_test_true, y_test_prob)
    plt.figure(figsize=(6, 5))
    plt.plot(fpr, tpr, label=f"AUC = {auc:.3f}")
    plt.plot([0, 1], [0, 1], "k--", alpha=0.6)
    plt.title("ROC Curve (Supervised)")
    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.legend(loc="lower right")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig("supervised_roc_curve.png")
    plt.close()

    out = {
        "model": "MobileNetV2 supervised classifier",
        "image_size": IMG_SIZE,
        "batch_size": BATCH_SIZE,
        "epochs_head": HEAD_EPOCHS,
        "epochs_fine_tune": FINE_TUNE_EPOCHS,
        "best_threshold_validation_accuracy": threshold,
        "validation_accuracy_at_best_threshold": val_best_acc,
        "test_metrics": {
            "accuracy": float(acc),
            "precision": float(precision),
            "recall": float(recall),
            "f1_score": float(f1),
            "auc": float(auc),
        },
        "class_names": class_names,
        "class_counts_train": class_counts,
    }
    with open("results_supervised.json", "w", encoding="utf-8") as fp:
        json.dump(out, fp, indent=2)

    print("\nSaved artifacts:")
    print("- supervised_train_val_accuracy.png")
    print("- supervised_train_val_loss.png")
    print("- supervised_confusion_matrix.png")
    print("- supervised_roc_curve.png")
    print("- results_supervised.json")


if __name__ == "__main__":
    main()
