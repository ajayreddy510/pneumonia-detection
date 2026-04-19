import os
import shutil
import kagglehub
from PIL import Image

# Download the dataset
dataset_path = kagglehub.dataset_download("paultimothymooney/chest-xray-pneumonia")
base_dir = os.path.join(dataset_path, "chest_xray")

# Find a normal image in training data
train_normal_dir = os.path.join(base_dir, "train", "NORMAL")

if os.path.exists(train_normal_dir):
    # Get first normal image
    files = os.listdir(train_normal_dir)
    normal_images = [f for f in files if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    
    if normal_images:
        source_img = os.path.join(train_normal_dir, normal_images[0])
        dest_img = 'actual_normal_xray.jpg'
        
        # Copy the real normal X-ray
        img = Image.open(source_img)
        # Resize to 96x96 and convert to grayscale
        img = img.convert('L').resize((96, 96))
        img.save(dest_img)
        
        print(f"Copied real normal X-ray: {normal_images[0]}")
        print(f"Saved as: {dest_img}")
        print("This is a real NORMAL image from training data - should get LOW RISK!")
    else:
        print("No normal images found")
else:
    print(f"Directory not found: {train_normal_dir}")
