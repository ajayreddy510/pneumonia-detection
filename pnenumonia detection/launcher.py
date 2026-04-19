#!/usr/bin/env python3
"""
Pneumonia Detection System - Mode Launcher
Choose between Terminal Mode (CLI) or Web Mode (Streamlit)
"""

import os
import sys
import subprocess
import platform

def clear_screen():
    """Clear terminal screen"""
    os.system('cls' if platform.system() == 'Windows' else 'clear')

def main():
    while True:
        clear_screen()
        print("="*60)
        print("  PNEUMONIA DETECTION SYSTEM - MODE SELECTOR")
        print("="*60)
        print()
        print("  Choose execution mode:")
        print()
        print("  1. TERMINAL MODE (CLI)")
        print("     Analyze single X-ray from command line")
        print("     Usage: python cli_analysis.py image.jpg")
        print()
        print("  2. WEBSITE MODE (Streamlit)")
        print("     Web interface with authentication & batch analysis")
        print("     Access: http://localhost:8502")
        print()
        print("  3. EXIT")
        print()
        print("-"*60)
        
        choice = input("Select mode (1/2/3): ").strip()
        
        if choice == '1':
            print("\n" + "="*60)
            print("TERMINAL MODE - PNEUMONIA DETECTION")
            print("="*60)
            print()
            print("Usage:")
            print("  python cli_analysis.py <image_path> [-o output.csv]")
            print()
            print("Examples:")
            print("  python cli_analysis.py actual_normal_xray.jpg")
            print("  python cli_analysis.py myimage.jpg -o results.csv")
            print()
            print("-"*60)
            
            image_path = input("\nEnter image path: ").strip()
            
            if not image_path:
                input("\nNo image provided. Press Enter to return to menu...")
                continue
            
            # Run CLI analysis
            try:
                if 'venv-1' in os.getcwd() or '.venv' in os.getcwd():
                    python_exe = sys.executable
                else:
                    # Try to find python in virtual environment
                    python_exe = 'python'
                
                subprocess.run([python_exe, 'cli_analysis.py', image_path])
                input("\nPress Enter to return to menu...")
            except Exception as e:
                print(f"Error: {e}")
                input("Press Enter to return to menu...")
        
        elif choice == '2':
            print("\n" + "="*60)
            print("WEBSITE MODE - LAUNCHING STREAMLIT APP")
            print("="*60)
            print()
            print("Starting Streamlit server...")
            print("Access the app at: http://localhost:8502")
            print()
            print("Demo credentials:")
            print("  Email: demo@example.com")
            print("  Password: demo123")
            print()
            print("Press Ctrl+C to stop the server")
            print("-"*60 + "\n")
            
            try:
                if 'venv-1' in os.getcwd() or '.venv' in os.getcwd():
                    python_exe = sys.executable
                else:
                    python_exe = 'python'
                
                subprocess.run([python_exe, '-m', 'streamlit', 'run', 'streamlit_app_final.py'])
            except KeyboardInterrupt:
                print("\n\nServer stopped.")
                input("Press Enter to return to menu...")
            except Exception as e:
                print(f"Error: {e}")
                input("Press Enter to return to menu...")
        
        elif choice == '3':
            print("\nGoodbye!")
            sys.exit(0)
        
        else:
            input("\nInvalid choice. Press Enter to try again...")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nApplication closed.")
        sys.exit(0)
