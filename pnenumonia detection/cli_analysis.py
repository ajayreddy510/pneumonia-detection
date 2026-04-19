#!/usr/bin/env python3
"""
Command-line interface for pneumonia detection
Run directly from terminal: python cli_analysis.py
"""

import os
import sys
import argparse
import numpy as np
from PIL import Image
from datetime import datetime
import csv

# Import from streamlit app
sys.path.insert(0, os.path.dirname(__file__))

try:
    from streamlit_app_final import load_model, analyze_image
except ImportError:
    print("Error: Could not import from streamlit_app_final")
    sys.exit(1)


def analyze_single_image(image_path, output_csv=None):
    """Analyze a single X-ray image from command line"""
    
    # Load image
    if not os.path.exists(image_path):
        print(f"Error: Image not found - {image_path}")
        return False
    
    try:
        img = Image.open(image_path).convert('L').resize((96, 96))
    except Exception as e:
        print(f"Error loading image: {e}")
        return False
    
    # Load model and analyze
    print("\n" + "="*60)
    print("PNEUMONIA DETECTION - TERMINAL MODE")
    print("="*60)
    print(f"Image: {os.path.basename(image_path)}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-"*60)
    
    try:
        print("Loading model...")
        model = load_model()
        
        print("Analyzing image...")
        result = analyze_image(img, model)
        
        # Display results
        print("\nRESULTS:")
        print(f"  Risk Level:     {result['risk']} ({result['severity']})")
        print(f"  Accuracy:       {result['confidence']:.1f}%")
        print(f"\nMETRICS:")
        print(f"  MSE Score:      {result['mse']:.6f}")
        print(f"  SSIM Score:     {result['ssim']:.6f}")
        print(f"  Hybrid Score:   {result['hybrid']:.6f}")
        print(f"\nERROR STATISTICS:")
        print(f"  Mean Error:     {result['error_mean']:.6f}")
        print(f"  Std Deviation:  {result['error_std']:.6f}")
        print(f"  Max Error:      {result['error_max']:.6f}")
        print(f"\nINTERPRETATION:")
        print(f"  {result['message']}")
        print("="*60)
        
        # Save to CSV if requested
        if output_csv:
            with open(output_csv, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['Metric', 'Value'])
                writer.writerow(['Filename', os.path.basename(image_path)])
                writer.writerow(['Timestamp', datetime.now().isoformat()])
                writer.writerow(['Risk Level', result['risk']])
                writer.writerow(['Severity', result['severity']])
                writer.writerow(['Accuracy', f"{result['confidence']:.2f}%"])
                writer.writerow(['MSE Score', f"{result['mse']:.6f}"])
                writer.writerow(['SSIM Score', f"{result['ssim']:.6f}"])
                writer.writerow(['Hybrid Score', f"{result['hybrid']:.6f}"])
                writer.writerow(['Mean Error', f"{result['error_mean']:.6f}"])
                writer.writerow(['Std Deviation', f"{result['error_std']:.6f}"])
                writer.writerow(['Max Error', f"{result['error_max']:.6f}"])
            print(f"\nResults saved to: {output_csv}")
        
        return True
        
    except Exception as e:
        print(f"Error during analysis: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    parser = argparse.ArgumentParser(
        description='Pneumonia Detection - Command Line Interface',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli_analysis.py image.jpg              # Analyze single image
  python cli_analysis.py image.jpg -o result.csv  # Save results to CSV
        """
    )
    
    parser.add_argument('image', help='Path to X-ray image (JPG, PNG, etc.)')
    parser.add_argument('-o', '--output', help='Output CSV file path (optional)')
    
    args = parser.parse_args()
    
    success = analyze_single_image(args.image, args.output)
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
