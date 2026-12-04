cd src

if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python -m venv venv
else
    echo "Virtual environment already exists."
fi

source venv/bin/activate

pip install -r requirements.txt

# pip uninstall -y opencv-python
# pip install opencv-python-headless
# La interfaz usa Qt (PySide6): en Linux con X11 necesita la libreria del sistema libxcb-cursor
if [ "$(uname)" = "Linux" ] && ! ldconfig -p 2>/dev/null | grep -q libxcb-cursor; then
    echo "AVISO: falta libxcb-cursor (la necesita la interfaz Qt). Instalala con:"
    echo "  Debian/Ubuntu: sudo apt install libxcb-cursor0"
    echo "  Fedora:        sudo dnf install xcb-util-cursor"
    echo "  Arch:          sudo pacman -S xcb-util-cursor"
fi
