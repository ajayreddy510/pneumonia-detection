# Pneumonia Detection from Chest X-Rays

Pneumonia detection on pediatric chest X-rays using two approaches:

1. **Unsupervised:** a deep convolutional autoencoder trained only on normal X-rays, with hybrid MSE + SSIM anomaly scoring.
2. **Supervised:** a MobileNetV2 transfer-learning classifier.

Built with Python, TensorFlow/Keras and scikit-learn on the Kermany et al. Pediatric Chest X-Ray dataset. The project folder also includes an IEEE-format research paper, a report and a presentation.

> All project files are in the [`pnenumonia detection/`](pnenumonia%20detection/) folder.

---

## Results

### Supervised classifier (MobileNetV2)

| Metric | Test score |
|---|---|
| Accuracy | 0.877 |
| Precision | 0.883 |
| Recall | 0.926 |
| F1-score | 0.904 |
| ROC-AUC | 0.948 |

### Unsupervised autoencoder (hybrid MSE + SSIM score)

| Model | ROC-AUC |
|---|---|
| **Convolutional autoencoder** | **0.698** (95% CI 0.617–0.775, permutation p = 0.001) |
| Isolation Forest baseline | 0.552 |
| PCA baseline | 0.443 |

The autoencoder outperformed both baselines with statistically significant ΔAUC (vs PCA: +0.193, p = 0.003; vs Isolation Forest: +0.338, p = 0.001).

---

## How it works

**Autoencoder (332,801 parameters)**
- Input: 96 × 96 grayscale X-rays
- Encoder: Conv2D 32 → 64 → 128 filters with max pooling, 12 × 12 × 128 bottleneck
- Decoder: symmetric upsampling and convolution layers
- Trained on normal images only (Adam, MSE loss, 10 epochs, batch size 64)
- Anomaly score: `s = 0.5 × normalized MSE + 0.5 × normalized (1 − SSIM)`
- Evaluation: bootstrap confidence intervals and permutation tests

**Supervised classifier**
- MobileNetV2 backbone at 160 × 160, classification head training followed by fine-tuning
- Decision threshold tuned on the validation set

---

## Project structure

```
pnenumonia detection/
├── pneumonia_autoencoder.py            # Autoencoder training, scoring and statistical tests
├── pneumonia_supervised_classifier.py  # MobileNetV2 supervised classifier
├── cli_analysis.py / launcher.py       # Command-line and app launchers
├── results_summary.json                # Autoencoder metrics
├── results_supervised.json             # Classifier metrics
├── *.png                               # ROC curves, confusion matrix, score distributions
└── pad final report / research paper / ppt
```

---

## Getting started

```bash
cd "pnenumonia detection"
pip install tensorflow scikit-learn scikit-image numpy matplotlib seaborn kagglehub
python pneumonia_autoencoder.py
```

The script downloads the dataset on first run, trains the autoencoder, generates all figures and prints the metrics.

---

> **Disclaimer:** This is an academic research project. It is not a medical device and must not be used for clinical diagnosis.
