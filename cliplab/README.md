# ClipLab

Descargador personal de vídeos públicos de TikTok e Instagram que tienes permiso de guardar. GitHub Pages solo publica la interfaz; **no ejecuta el servidor**.

## Windows (ordenador propio)

1. Descarga esta carpeta del repositorio (puedes bajar el repositorio como ZIP y extraer solo la carpeta cliplab). Necesitas Python 3.10 o superior.
2. Abre PowerShell dentro de cliplab.
3. Instala dependencias: `py -m pip install -U yt-dlp flask waitress`
4. Opcional: instala FFmpeg y añádelo al PATH para poder combinar vídeo y sonido cuando estén separados.
5. Inicia: `py server.py`
6. Abre http://127.0.0.1:8765/ y usa la clave que aparece en la consola.

## iPhone desde cualquier lugar

Instala Tailscale en el iPhone, con la misma red privada que tu PC. En PowerShell como administrador, manteniendo el servidor anterior abierto, ejecuta:

```powershell
tailscale serve --bg --https=8443 http://127.0.0.1:8765
```

Si se pide activar HTTPS, sigue las instrucciones de Tailscale. Abre en Safari la URL HTTPS que devuelve el comando, incluido el puerto 8443. También puedes guardarla en la pantalla de inicio o introducirla en la página de GitHub Pages. No utilices Funnel ni abras puertos del router. El PC debe permanecer encendido y conectado. Si el puerto ya está utilizado por otra aplicación, elige otro libre.

## Privacidad y límites

- No se envían archivos a GitHub. El servidor obtiene el vídeo en una carpeta temporal de tu PC y lo elimina al completar/cerrar la respuesta. Un cierre forzado del proceso puede dejar archivos temporales.
- Solo descargas de contenido público y autorizado; no se usan cookies de cuentas privadas ni se retiran marcas de agua incrustadas.
- Un MP4 a la vez, límite final de 100 MB. El límite previo depende de que la plataforma informe el tamaño.
- La clave cambia al reiniciar salvo que configures CLIPLAB_TOKEN como variable de entorno. No publiques tu clave.
- El servidor es local y Tailscale Serve lo expone únicamente a tu red privada según sus reglas de acceso.
- Para actualizar los extractores: `py -m pip install -U yt-dlp`. TikTok o Instagram pueden bloquear peticiones o cambiar su formato.

Referencias: https://github.com/yt-dlp/yt-dlp y https://tailscale.com/docs/reference/tailscale-cli/serve
