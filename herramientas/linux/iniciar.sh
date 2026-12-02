#!/usr/bin/env bash
cd "$(dirname "$0")/../.."

# Limpiar variables de entorno de Qt que cv2 o paquetes de terceros hayan podido contaminar
if [ -n "$QT_QPA_PLATFORM_PLUGIN_PATH" ] && [[ "$QT_QPA_PLATFORM_PLUGIN_PATH" == *"cv2"* ]]; then
    unset QT_QPA_PLATFORM_PLUGIN_PATH
fi
if [ -n "$QT_QPA_FONTDIR" ] && [[ "$QT_QPA_FONTDIR" == *"cv2"* ]]; then
    unset QT_QPA_FONTDIR
fi

# Comprobar librerías xcb críticas para Qt 6 en entornos basados en Debian/Ubuntu
MISSING_XCB=()
for lib in libxcb-cursor.so.0 libxcb-icccm.so.4 libxcb-image.so.0 libxcb-keysyms.so.1 libxcb-render-util.so.0; do
    if ! ldconfig -p 2>/dev/null | grep -q "$lib"; then
        MISSING_XCB+=("$lib")
    fi
done

if [ ${#MISSING_XCB[@]} -gt 0 ]; then
    echo "================================================================"
    echo "  [AVISO] Faltan librerías XCB de Qt 6 en el sistema:"
    for m in "${MISSING_XCB[@]}"; do
        echo "    - $m"
    done
    echo "  Para resolverlo en distribuciones basadas en Ubuntu/Debian:"
    echo "    sudo apt-get install -y libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0"
    echo "================================================================"
fi

if [ -f "dist/Open_OCReader/Open_OCReader" ]; then
    ./dist/Open_OCReader/Open_OCReader "$@"
elif [ -d "venv" ]; then
    source venv/bin/activate
    python3 src/ocr_tool.py "$@"
else
    python3 src/ocr_tool.py "$@"
fi
