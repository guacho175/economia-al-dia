# Economía al Día

Panel de indicadores económicos de Chile creado por **Orbynex Digital**.

Sitio previsto en [economialdia.galindezdev.lat](https://economialdia.galindezdev.lat/).

## Funciones

- Últimos valores publicados por [Mindicador](https://mindicador.cl/), con fecha de cada serie.
- Categorías, gráficos interactivos con cursor, tacto y teclado, e historial.
- Diseño adaptable a móviles y escritorio.
- Páginas con HTML generado en el servidor, metadatos, datos estructurados, URL canónicas, sitemap y robots.txt.

## Actualización diaria

El ciclo comienza a las 12:17 UTC. El cron se ejecuta cada 3 horas y consulta solo lo pendiente. El resumen y cada serie se registran por separado en Cloudflare KV. Si falla una consulta, se conserva el último dato válido y se vuelve a intentar en el siguiente intervalo. Cuando el ciclo está completo, no se realizan más consultas hasta el día siguiente. El estado se publica en /estado/ y /estado.json. Las fechas visibles corresponden a la fuente y pueden tener rezago.

## Desarrollo local

Requiere Python 3.10 o superior.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py runserver
```

Abre http://127.0.0.1:8000/. Django guarda cada respuesta válida en `.cache/mindicador` por día UTC.

## Cloudflare

El sitio público se sirve mediante un Worker JavaScript. Las plantillas Django generan el HTML inicial del Worker con este comando.

```powershell
python scripts/build_worker.py
```

`wrangler.toml` define el Worker, la tarea diaria, el subdominio y el enlace a KV. El identificador del espacio KV es público y corresponde a esta instalación. Para otra cuenta, crea un espacio KV y reemplaza su identificador y dominio.

Para desplegar cambios desde una consola con el perfil autorizado, instala las dependencias de Python y usa Wrangler con la cuenta correspondiente.

```powershell
npx wrangler deploy --profile NOMBRE_DEL_PERFIL
```

También se puede usar `CLOUDFLARE_API_TOKEN` con los permisos necesarios y `CLOUDFLARE_ACCOUNT_ID` para automatizar el despliegue. La compilación necesita Python y Django instalados. Nunca subas tokens al repositorio.

La tarea programada carga los datos después del despliegue. Para una carga inicial local, `python scripts/seed.py` genera `.build/seed.json` con datos públicos. La clave de KV es `snapshot` y el archivo contiene el valor JSON.

## Indexación

- `/sitemap.xml` enumera el inicio, categorías y detalles.
- `/robots.txt` permite el rastreo y enlaza el sitemap.
- Cada página incluye título, descripción, URL canónica y JSON-LD.

La propiedad de prefijo de URL de Economía al Día usa el archivo público de verificación `/google60668a425c741f2f.html`, servido por el Worker. Consérvalo para mantener la verificación en Google Search Console. Envía `/sitemap.xml` desde esa propiedad. La inclusión en buscadores y respuestas de IA depende de cada servicio.

## Seguridad y correo

El Worker redirige HTTP a HTTPS y entrega HSTS, CSP, Referrer-Policy, X-Frame-Options y X-Content-Type-Options. La política CSP permite recursos del propio sitio y prohíbe su inclusión en marcos.

En Cloudflare, el subdominio `economialdia.galindezdev.lat` publica SPF `v=spf1 -all` y `_dmarc.economialdia.galindezdev.lat` publica `v=DMARC1; p=reject; adkim=s; aspf=s`, dado que el panel no envía correo. Revisa estos registros si se incorpora envío de correo.

El dominio raíz `galindezdev.lat` publica SPF `v=spf1 -all` y `_dmarc.galindezdev.lat` publica `v=DMARC1; p=reject; adkim=s; aspf=s`, tras confirmar que no se usa para correo. Revisa estos registros antes de habilitar remitentes. La zona `galindezdev.lat` tiene TLS mínimo 1.2 para todos sus nombres administrados por Cloudflare. Se configuró a nivel de zona sin contratar Advanced Certificate Manager. Un cambio de TLS a nivel de zona afecta a todos sus nombres. Cloudflare requiere Advanced Certificate Manager para configurar TLS por nombre. Antes de definir SPF o DMARC en el dominio raíz, inventaría sus remitentes legítimos.
## Fuente

Mindicador es un servicio externo. Revisa sus condiciones de uso antes de redistribuir datos. Este proyecto no incluye una licencia para los datos de terceros.



## Información legal del panel

Las rutas `/privacidad/`, `/cookies/` y `/terminos/` describen las funciones de Economía al Día. La política identifica al responsable, explica el procedimiento de derechos y señala el correo de privacidad. No se crean buzones ni integraciones de correo. La recepción y gestión del correo son responsabilidad del operador.

Antes de incorporar funciones nuevas, revisa las finalidades, bases jurídicas, proveedores, transferencias y plazos de conservación. La operación del canal de privacidad, la configuración de registros de Cloudflare y las garantías contractuales requieren revisión del responsable.
