#!/usr/bin/env python3
"""
TRON 3D Setup Test
Test script to verify 3D dependencies and setup.
"""

import sys
import importlib

def test_imports():
    """Test if all required modules can be imported."""
    modules = [
        'moderngl',
        'moderngl_window', 
        'numpy',
        'pyrr',
        'glfw'
    ]
    
    print("🧪 Testing 3D Dependencies...")
    print("=" * 40)
    
    all_good = True
    for module in modules:
        try:
            importlib.import_module(module)
            print(f"✅ {module}")
        except ImportError as e:
            print(f"❌ {module}: {e}")
            all_good = False
    
    print("=" * 40)
    if all_good:
        print("🎉 All dependencies are working!")
        return True
    else:
        print("❌ Some dependencies are missing.")
        print("Run: pip install -r requirements.txt")
        return False

def test_opengl():
    """Test OpenGL context creation."""
    try:
        import moderngl
        import moderngl_window as mglw
        
        print("\n🔧 Testing OpenGL Context...")
        
        # Try to create a context
        ctx = moderngl.create_context(standalone=True)
        print(f"✅ OpenGL Version: {ctx.version_code}")
        print(f"✅ Vendor: {ctx.info['GL_VENDOR']}")
        print(f"✅ Renderer: {ctx.info['GL_RENDERER']}")
        
        ctx.release()
        return True
        
    except Exception as e:
        print(f"❌ OpenGL Error: {e}")
        return False

def main():
    """Main test function."""
    print("🎮 TRON 3D Setup Test")
    print("=" * 30)
    
    # Test imports
    imports_ok = test_imports()
    
    if imports_ok:
        # Test OpenGL
        opengl_ok = test_opengl()
        
        if opengl_ok:
            print("\n🚀 Ready to launch TRON 3D!")
            print("Run: python launch_3d.py")
            return 0
        else:
            print("\n❌ OpenGL issues detected.")
            print("Update your graphics drivers.")
            return 1
    else:
        print("\n❌ Missing dependencies.")
        return 1

if __name__ == "__main__":
    sys.exit(main())

