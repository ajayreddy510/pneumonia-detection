import numpy as np
from PIL import Image

# Create a synthetic low-risk (normal) X-ray image
np.random.seed(42)
img = np.random.normal(loc=130, scale=15, size=(96, 96)).astype(np.uint8)

# Add some realistic patterns (lungs area)
for i in range(96):
    for j in range(96):
        dist_from_center = ((i - 48)**2 + (j - 48)**2) ** 0.5
        if dist_from_center < 35:
            img[i, j] = np.clip(img[i, j] + int(8 * np.exp(-dist_from_center / 15)), 0, 255)

# Add subtle vertical lines (ribs)
for i in range(20, 76, 8):
    img[:, i] = np.clip(img[:, i] * 0.90, 0, 255)

# Save as test image
img_pil = Image.fromarray(img.astype(np.uint8), 'L')
img_pil.save('low_risk_sample.jpg')
print("Created low_risk_sample.jpg")
