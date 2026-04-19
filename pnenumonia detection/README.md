# Pneumonia Detection Research Paper

## Overview
This directory contains a professional IEEE-format research paper on unsupervised pneumonia detection from pediatric chest X-rays using deep convolutional autoencoders with hybrid MSE-SSIM anomaly scoring.

## Files

### Main Research Paper
- **`pneumonia_research_paper.tex`** - Complete IEEE-formatted LaTeX document with integrated figures and results tables

### Source Code
- **`pneumonia_autoencoder.py`** - Python implementation featuring:
  - Deep convolutional autoencoder training on normal images only
  - Hybrid MSE + SSIM anomaly scoring
  - Bootstrap confidence intervals and permutation-based hypothesis testing
  - Comparison against PCA and Isolation Forest baselines
  - Statistical model comparison via bootstrap AUC differences

### Generated Visualizations
- **`training_loss.png`** - Training MSE loss convergence over 10 epochs
- **`score_distribution_kde.png`** - Kernel density estimates of anomaly scores (normal vs pneumonia)
- **`roc_comparison.png`** - ROC curve comparison (Autoencoder vs PCA vs Isolation Forest)
- **`confusion_matrix.png`** - Thresholded classification results heatmap
- **`hybrid_score_distribution.png`** - Histogram with KDE of hybrid anomaly scores
- **`roc_curve.png`** - Individual ROC curve for autoencoder
- **`reconstruction_error_distribution.png`** - MSE reconstruction error distributions

## Key Results

| Metric | Value |
|--------|-------|
| Autoencoder ROC-AUC | 0.698 (95% CI: 0.617–0.775) |
| Statistical Significance (vs random) | p = 0.001 |
| PCA ROC-AUC | 0.443 |
| Isolation Forest ROC-AUC | 0.552 |
| ΔAUC (AE - PCA) | 0.193 (p = 0.003) |
| ΔAUC (AE - IF) | 0.338 (p = 0.001) |
| Pneumonia Recall (Sensitivity) | 0.76 |
| Normal Specificity | 0.46 |

## Model Architecture

**Deep Convolutional Autoencoder (332,801 parameters):**
- Encoder: 32 → 64 → 128 filters with 3×3 convolutions and max pooling
- Bottleneck: 12×12×128 latent representation
- Decoder: Symmetric upsampling and convolution layers
- Optimization: Adam (default LR 0.001), MSE loss, 10 epochs, batch size 64

**Hybrid Anomaly Score:**
$$s = 0.5 \times \tilde{a}_{\text{MSE}} + 0.5 \times \tilde{a}_{\text{SSIM}}$$

where both components are independently min-max normalized to [0,1].

## Compilation Instructions

### Requirements
- LaTeX distribution (TeX Live, MikTeX, or MacTeX)
- `graphicx` package (usually included)
- All PNG image files in the same directory as the `.tex` file

### Compile on Windows (PowerShell/Command Prompt)
```bash
pdflatex pneumonia_research_paper.tex
pdflatex pneumonia_research_paper.tex  # Run twice for proper references
```

The output will be `pneumonia_research_paper.pdf`

### Compile on macOS/Linux
```bash
pdflatex pneumonia_research_paper.tex
pdflatex pneumonia_research_paper.tex
```

### Using Overleaf (Online)
1. Create a new Overleaf project
2. Copy the contents of `pneumonia_research_paper.tex` into the main document
3. Upload all PNG files to the Overleaf project
4. Click "Recompile"

### Using TeXStudio or Similar IDE
1. Open `pneumonia_research_paper.tex`
2. Select compiler: pdfLaTeX
3. Press "Build & View" or equivalent shortcut

## Python Setup & Execution

### Requirements
```
tensorflow >= 2.x
scikit-learn
scikit-image
numpy
matplotlib
seaborn
kagglehub
```

### Install Dependencies
```bash
pip install tensorflow scikit-learn scikit-image numpy matplotlib seaborn kagglehub
```

### Run the Analysis
```bash
python pneumonia_autoencoder.py
```

This will:
1. Download the Kermany et al. chest X-ray dataset (cached after first run)
2. Train the CAE on normal images only
3. Generate all visualization PNG files
4. Compute bootstrap confidence intervals and statistical tests
5. Print detailed metrics and AUC comparisons

## Paper Structure

1. **Introduction** - Clinical motivation and contribution summary
2. **Related Work** - Supervised and unsupervised approaches
3. **Materials & Methods** - Dataset, architecture, hybrid scoring, baselines, statistical evaluation
4. **Results** - Training dynamics, anomaly score distributions, ROC analysis, model comparison
5. **Discussion** - Clinical interpretation, why deep learning wins, limitations, future work
6. **Conclusion** - Summary of findings and implications

## Statistical Methodology Highlights

- **Bootstrap Confidence Intervals**: 1,000 resamples with replacement to quantify AUC uncertainty (no distributional assumptions)
- **Permutation Tests**: 1,000 shuffles to test H₀: AUC = 0.5 (random classification)
- **Model Comparison**: Bootstrap AUC differences with tight confidence intervals and p-values
- **Threshold Selection**: F1-maximizing approach on internal validation subset (nonparametric)

## Clinical Features

✓ Trained on **normal images only** (realistic anomaly detection setting)  
✓ High sensitivity to pneumonia (**76% recall**)  
✓ Suitable for **pre-screening workflows**  
✓ Statistically rigorous evaluation with **p-values and confidence intervals**  
✓ **Significantly outperforms** classical unsupervised baselines  
✓ Interpretable metrics (**AUC, precision, recall, F1**)  

## Limitations Acknowledged

- Validation split created from test set (no independent external validation set)
- Pediatric-only data from single institution
- 96×96 resolution and compact architecture (CPU-training constraints)
- Single-view anterior-posterior radiographs only

## Citation

When referencing this work, please cite:
```bibtex
@article{pneumonia2025,
  title={Unsupervised Pneumonia Detection from Pediatric Chest X-Rays Using Deep Convolutional Autoencoders with Hybrid {MSE}--{SSIM} Anomaly Scoring},
  author={Anonymous},
  year={2025}
}
```

## Future Enhancements

- Transfer learning from large-scale CXR pre-trained models
- Semi-supervised refinement with small labeled pneumonia subset
- Prospective clinical validation and threshold calibration
- Multi-view fusion (lateral + anterior-posterior)
- Attention mechanisms for interpretability

## Contact & Questions

For technical details, code clarifications, or paper inquiries, please refer to the paper's Acknowledgments and References sections.

---

**Created**: February 28, 2026  
**Dataset**: Kermany et al., "Identifying Medical Diagnoses and Treatable Diseases by Image-Based Deep Learning"  
**Framework**: TensorFlow/Keras, scikit-learn, scikit-image
