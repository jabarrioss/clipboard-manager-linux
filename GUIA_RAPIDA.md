# 📋 Guía Rápida - Clipboard Manager

## 🎉 ¡Instalación Completada!

Tu gestor de portapapeles está instalado y funcionando. Aquí está todo lo que necesitas saber para usarlo.

## 🚀 Estado Actual

✅ Aplicación instalada  
✅ Base de datos cifrada creada  
✅ Icono en la bandeja del sistema  
✅ Autoarranque configurado  
✅ Monitoreo de portapapeles activo  

## 📍 Cómo Usar

### Copiar y Guardar

1. **Copia cualquier texto o imagen** con `Ctrl+C` como siempre
2. El gestor **guarda automáticamente** todo en el historial cifrado
3. Puedes copiar hasta **1000 elementos** (configurable)

### Acceder al Historial

Hay 3 formas de abrir el gestor:

1. **Atajo de teclado**: Presiona `Ctrl+Shift+V`
2. **Icono de bandeja**: Haz clic en el icono del portapapeles en la barra superior
3. **Doble clic**: En el icono de la bandeja

### Pegar del Historial

1. Abre el gestor (`Ctrl+Shift+V`)
2. **Busca** lo que necesitas en la barra de búsqueda
3. **Doble clic** en el elemento que quieres pegar
4. El elemento se copia al portapapeles
5. Pega con `Ctrl+V` donde lo necesites

## 🔧 Funciones Principales

### Búsqueda Inteligente

- Escribe en la barra de búsqueda para filtrar
- Busca por contenido, no solo por títulos
- Funciona con texto e imágenes

### Filtros

- **Todo**: Muestra todo el historial
- **Texto**: Solo entradas de texto
- **Imágenes**: Solo imágenes

### Favoritos

- Haz clic en la ⭐ para marcar elementos importantes
- Los favoritos aparecen primero en la lista

### Eliminar

- Selecciona un elemento
- Presiona la tecla `Delete` o usa el botón de eliminar

## 🔒 Seguridad

### Datos Sensibles

El gestor **detecta automáticamente**:
- 🔑 API Keys (AWS, OpenAI, GitHub, etc.)
- 🎫 Tokens JWT
- 🔐 Claves SSH privadas
- 💳 Números de tarjetas de crédito
- 🔒 Contraseñas (por entropía)

Los elementos sensibles se marcan con un icono de advertencia ⚠️

### Gestores de Contraseñas

**No se guarda el portapapeles** de estas aplicaciones:
- KeePassXC
- Bitwarden
- 1Password
- LastPass
- KeePass

### Cifrado

- Base de datos cifrada con **AES-256**
- Clave guardada en el **keyring del sistema** (GNOME Keyring)
- Totalmente automático, no necesitas hacer nada

## ⚙️ Configuración

### Archivo de Configuración

Ubicación: `~/.config/clipboardmanager/config.ini`

```ini
[General]
max_history_items = 1000
hotkey = ctrl+shift+v
startup_minimized = true

[Security]
skip_sensitive = false
blacklist_apps = keepassxc,bitwarden,1password,lastpass,keepass

[Storage]
image_size_threshold_kb = 500
max_image_size_mb = 10
```

### Cambiar el Atajo

Edita el archivo de configuración y cambia:
```ini
hotkey = ctrl+alt+v
```

### Límite de Historial

Para guardar más elementos:
```ini
max_history_items = 5000
```

## 📁 Ubicaciones

| Archivo | Ubicación |
|---------|-----------|
| Base de datos | `~/.local/share/clipboardmanager/clipboard.db` |
| Imágenes | `~/.local/share/clipboardmanager/images/` |
| Logs | `~/.local/share/clipboardmanager/clipboardmanager.log` |
| Config | `~/.config/clipboardmanager/config.ini` |
| Autostart | `~/.config/autostart/clipboardmanager.desktop` |

## 🔄 Control de la Aplicación

### Iniciar

```bash
# Desde el directorio del proyecto
./start-clipboardmanager.sh
```

O simplemente **reinicia tu sesión** - se inicia automáticamente.

### Detener

```bash
# Opción 1: Desde el icono de bandeja
Clic derecho → Salir

# Opción 2: Desde terminal
pkill -f clipboardmanager
```

### Ver Logs

```bash
# Ver los últimos logs
tail -f ~/.local/share/clipboardmanager/clipboardmanager.log

# Ver todo el archivo
cat ~/.local/share/clipboardmanager/clipboardmanager.log
```

### Reiniciar

```bash
pkill -f clipboardmanager && sleep 1 && ./start-clipboardmanager.sh &
```

## 🐛 Solución de Problemas

### El icono no aparece en la bandeja

**En GNOME**: Necesitas instalar una extensión
```bash
sudo apt install gnome-shell-extension-appindicator
```

Luego reinicia GNOME (`Alt+F2`, escribe `r`, Enter)

### El atajo no funciona

1. Verifica que estés en **X11** (no Wayland)
2. Revisa los logs para ver si hay errores
3. Prueba cambiando el atajo en la configuración

### No guarda el portapapeles

1. Verifica que la aplicación esté corriendo:
   ```bash
   ps aux | grep clipboardmanager
   ```

2. Revisa los logs:
   ```bash
   tail -20 ~/.local/share/clipboardmanager/clipboardmanager.log
   ```

### Error de base de datos

Si la base de datos se corrompe:
```bash
# Hacer backup
cp ~/.local/share/clipboardmanager/clipboard.db{,.backup}

# Eliminar y regenerar
rm ~/.local/share/clipboardmanager/clipboard.db

# Reiniciar la aplicación
./start-clipboardmanager.sh
```

## 💡 Consejos

1. **Usa favoritos**: Marca elementos que uses frecuentemente
2. **Busca eficientemente**: No necesitas scroll, solo busca
3. **Limpia regularmente**: Elimina elementos viejos que no necesites
4. **Configura el límite**: Ajusta según tus necesidades de memoria
5. **Revisa los logs**: Si algo no funciona, siempre revisa los logs

## 🎨 Personalización

### Cambiar el tamaño de imágenes

En `config.ini`:
```ini
[Storage]
image_size_threshold_kb = 1000  # Más espacio en DB
max_image_size_mb = 20          # Imágenes más grandes
```

### Agregar más apps a la lista negra

```ini
[Security]
blacklist_apps = keepassxc,bitwarden,mi_app_secreta
```

## 📊 Estadísticas

Para ver cuántos elementos tienes:
```bash
sqlite3 ~/.local/share/clipboardmanager/clipboard.db "SELECT COUNT(*) FROM clipboard_history;"
```

Para ver el tamaño de la base de datos:
```bash
du -h ~/.local/share/clipboardmanager/clipboard.db
```

## 🆘 Ayuda

Si necesitas ayuda:

1. **Revisa los logs** primero
2. **Lee esta guía** completa
3. **Revisa el README.md** principal
4. **Abre un issue** en GitHub con:
   - Descripción del problema
   - Logs relevantes
   - Versión del sistema
   - Pasos para reproducir

## 🎯 Comandos Útiles

```bash
# Ver estado
ps aux | grep clipboardmanager

# Ver logs en tiempo real
tail -f ~/.local/share/clipboardmanager/clipboardmanager.log

# Reiniciar
pkill -f clipboardmanager && ./start-clipboardmanager.sh &

# Limpiar historial (ten cuidado!)
rm ~/.local/share/clipboardmanager/clipboard.db

# Ver configuración
cat ~/.config/clipboardmanager/config.ini

# Deshabilitar autoarranque
rm ~/.config/autostart/clipboardmanager.desktop

# Habilitar autoarranque
cp clipboardmanager.desktop ~/.config/autostart/
```

---

## ✅ Checklist de Inicio

- [ ] Aplicación iniciada y corriendo
- [ ] Icono visible en la bandeja del sistema
- [ ] Atajo `Ctrl+Shift+V` funciona
- [ ] Copié algo y aparece en el historial
- [ ] Puedo pegar del historial
- [ ] Autoarranque configurado

¡Disfruta tu nuevo gestor de portapapeles! 🎉
