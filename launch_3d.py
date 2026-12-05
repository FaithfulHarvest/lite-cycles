#!/usr/bin/env python3
"""
TRON 3D Game Launcher
Easy launcher for the 3D TRON Light Cycle game.
"""

import sys
import subprocess
import os
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed."""
    required_packages = [
        'moderngl',
        'moderngl_window',
        'numpy',
        'pyrr',
        'glfw'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    return missing_packages

def install_dependencies():
    """Install missing dependencies."""
    print("Installing required dependencies...")
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'])
        print("Dependencies installed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error installing dependencies: {e}")
        return False

def launch_game():
    """Launch the 3D TRON game."""
    print("🚀 Launching TRON 3D - Ultimate Light Cycles...")
    print("=" * 50)
    print("Controls:")
    print("  Player 1: Arrow Keys")
    print("  Player 2: WASD Keys")
    print("  F: Toggle Fullscreen")
    print("  ESC: Exit Game")
    print("=" * 50)
    
    try:
        # Try to run the ultimate version first
        if os.path.exists('tron_3d_ultimate.py'):
            subprocess.run([sys.executable, 'tron_3d_ultimate.py'])
        elif os.path.exists('tron_3d_enhanced.py'):
            subprocess.run([sys.executable, 'tron_3d_enhanced.py'])
        elif os.path.exists('tron_3d.py'):
            subprocess.run([sys.executable, 'tron_3d.py'])
        else:
            print("❌ No 3D game files found!")
            return False
    except KeyboardInterrupt:
        print("\n👋 Game closed by user")
    except Exception as e:
        print(f"❌ Error launching game: {e}")
        return False
    
    return True

def main():
    """Main launcher function."""
    print("🎮 TRON 3D Game Launcher")
    print("=" * 30)
    
    # Check dependencies
    missing = check_dependencies()
    
    if missing:
        print(f"❌ Missing dependencies: {', '.join(missing)}")
        print("🔧 Installing dependencies...")
        
        if not install_dependencies():
            print("❌ Failed to install dependencies. Please install manually:")
            print(f"   pip install {' '.join(missing)}")
            return 1
        
        # Check again after installation
        missing = check_dependencies()
        if missing:
            print(f"❌ Still missing dependencies: {', '.join(missing)}")
            return 1
    
    print("✅ All dependencies are installed!")
    
    # Launch the game
    if launch_game():
        print("🎉 Thanks for playing TRON 3D!")
        return 0
    else:
        print("❌ Failed to launch game")
        return 1

if __name__ == "__main__":
    sys.exit(main())

