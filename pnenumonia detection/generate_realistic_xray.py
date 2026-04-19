import numpy as np
from PIL import Image
import matplotlib.pyplot as plt

# Create a more realistic synthetic chest X-ray
np.random.seed(42)

# Start with realistic background intensity (air)
img = np.ones((96, 96)) * 200

# Add realistic lungs (darker areas)
y_center, x_center = 48, 48
for i in range(96):
    for j in range(96):
        # Distance from center
        dy, dx = i - y_center, j - x_center
        dist = np.sqrt(dy**2 + dx**2)
        
        # Left lung (brighter) - around x=30
        lung_dist_left = np.sqrt((dy)**2 + (j - 30)**2)
        if lung_dist_left < 28:
            intensity = 120 + 30 * np.exp(-lung_dist_left / 15)
            img[i, j] = min(img[i, j], intensity)
        
        # Right lung (brighter) - around x=66
        lung_dist_right = np.sqrt((dy)**2 + (j - 66)**2)
        if lung_dist_right < 28:
            intensity = 120 + 30 * np.exp(-lung_dist_right / 15)
            img[i, j] = min(img[i, j], intensity)
        
        # Mediastinum (center, brighter)
        if abs(j - 48) < 12:
            img[i, j] = max(img[i, j] * 0.95, np.clip(150 + 20*np.exp(-abs(j-48)/8), 100, 200))

# Add ribs (subtle vertical lines)
for i in range(96):
    for j in range(96):
        # Left side ribs
        for rib_x in [25, 32, 39]:
            if abs(j - rib_x) < 1:
                img[i, j] = np.clip(img[i, j] * 0.92, 50, 255)
        
        # Right side ribs
        for rib_x in [57, 64, 71]:
            if abs(j - rib_x) < 1:
                img[i, j] = np.clip(img[i, j] * 0.92, 50, 255)

# Add subtle horizontal lines (costophrenic angles)
for j in range(96):
    # Lower boundary
    if j > 70:
        img[75 + int(3*np.sin(j/10)), j] = np.clip(img[75 + int(3*np.sin(j/10)), j] * 0.88, 50, 255)

# Add diaphragm (lower border)
for j in range(96):
    diaphragm_y = int(72 + 3*np.sin(j/12))
    img[diaphragm_y, j] = np.clip(img[diaphragm_y, j] * 0.85, 50, 255)

# Add realistic noise
noise = np.random.normal(0, 3, (96, 96))
img = np.clip(img + noise, 0, 255)

# Normalize to reasonable range
img = np.clip(img, 50, 240)

# Convert to uint8 and save
img_pil = Image.fromarray(img.astype(np.uint8), 'L')
img_pil.save('low_risk_realistic.jpg')
print("Created low_risk_realistic.jpg - more realistic chest X-ray pattern")

# Show image for verification
plt.figure(figsize=(6, 6))
plt.imshow(img, cmap='gray')
plt.title('Realistic Synthetic Normal Chest X-ray')
plt.axis('off')
plt.tight_layout()
plt.savefig('low_risk_preview.png', dpi=100, bbox_inches='tight')
print("Saved preview as low_risk_preview.png")
