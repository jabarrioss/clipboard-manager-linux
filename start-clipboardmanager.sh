#!/bin/bash
# Script para iniciar Clipboard Manager

# Activar el entorno virtual y ejecutar la aplicación
cd "$(dirname "$0")"
source venv/bin/activate
exec clipboardmanager
