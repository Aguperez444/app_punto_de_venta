# Guía de Instalación en Red Local (Windows 10 / Windows 11)

Guía paso a paso para instalar y operar **APP_FARMACIA** en un local con **4 PCs en la misma red LAN** (3 conectadas por cable UTP al switch + 1 por Wi-Fi al Access Point conectado al mismo switch):

- **1 PC Principal (Windows 10):** aloja **PostgreSQL 16** (servicio nativo), el **servidor API REST (FastAPI)** como tarea de arranque automático, los **backups diarios** y opcionalmente el cliente Tkinter (y a futuro el frontend Next.js).
- **3 PCs Cliente (Windows 10 / Windows 11):** ejecutan el cliente de escritorio **`APP_FARMACIA.exe`** conectado por LAN al PostgreSQL de la PC Principal (sin necesidad de instalar Python ni PostgreSQL en los clientes).

---

## Paso 0 — Obtener el instalador `Setup_APP_FARMACIA.exe`

Tenés dos formas de generar el instalador de Windows:

### Opción A: Descargarlo compilado automáticamente desde GitHub Actions (Recomendada)
1. En GitHub, entrá a la pestaña **Actions** → workflow **Build Windows Binaries & Installer**.
2. Hacé clic en **Run workflow** (o creá y pusheá un tag como `git tag v2.1.0 && git push origin v2.1.0`).
3. Cuando termine, descargá el artefacto **`APP_FARMACIA-windows-bundles`** (o la sección *Releases* si usaste tag). Contiene:
   - `Setup_APP_FARMACIA_2.1.0.exe` (instalador recomendado para las 4 PCs)
   - `APP_FARMACIA-client-win64.zip` (cliente portable sin instalador)
   - `APP_FARMACIA-api-win64.zip` (servidor API portable sin instalador)

### Opción B: Compilarlo manualmente en una PC Windows
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt pyinstaller
python scripts/build_desktop.py --target all
# (Opcional) Con Inno Setup 6 instalado:
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" "installer\app_farmacia.iss"
```

---

## Paso 1 — Configurar IP fija y Red Privada en la PC Principal (Windows 10)

Para que las otras 3 PCs siempre encuentren al servidor aunque se reinicie el router:

1. **IP fija (elegir una opción):**
   - **Opción recomendada (Reserva DHCP en el router):** anotá la dirección MAC de la placa de red de la PC Principal (`ipconfig /all`) y en el router asignale una IP fija (ejemplo: **`192.168.1.100`**).
   - **Alternativa (IP estática en Windows 10):** *Configuración → Red e Internet → Ethernet → Editar asignación de IP → Manual (IPv4)*:
     - IP: `192.168.1.100` *(ajustar a la subred real de tu router, p. ej. `192.168.0.100`)*
     - Máscara: `255.255.255.0`
     - Puerta de enlace: IP del router (ej. `192.168.1.1`)
     - DNS: `1.1.1.1` / `8.8.8.8`
2. **Perfil de red en Privada:** en *Configuración → Red e Internet → Propiedades de Ethernet*, verificá que el perfil sea **Privado** (el script de firewall también puede cambiarlo automáticamente).

---

## Paso 2 — Instalar y configurar PostgreSQL 16 en la PC Principal (Windows 10)

1. Descargá e instalá **PostgreSQL 16 para Windows x64** desde `https://www.postgresql.org/download/windows/`.
   - Puerto por defecto: **`5432`**.
   - Guardá la contraseña del superusuario `postgres`.
   - PostgreSQL queda instalado como **Servicio de Windows (`postgresql-x64-16`)** con inicio automático incluso antes de iniciar sesión.

2. **Crear usuario dedicado y base de datos** (abrir *SQL Shell (psql)* o *pgAdmin*):
   ```sql
   CREATE USER farmacia WITH PASSWORD 'TU_CLAVE_SEGURA_AQUI';
   CREATE DATABASE farmacia OWNER farmacia;
   GRANT ALL PRIVILEGES ON DATABASE farmacia TO farmacia;
   ```

3. **Habilitar conexiones desde la red local (LAN):**
   Abrí el Bloc de notas como **Administrador** y editá ambos archivos en `C:\Program Files\PostgreSQL\16\data\`:

   - En **`postgresql.conf`**, buscá y dejá descomentado:
     ```ini
     listen_addresses = '*'
     port = 5432
     ```
   - En **`pg_hba.conf`**, agregá al final la línea de tu subred LAN (ej. `192.168.1.0/24`):
     ```text
     host    farmacia        farmacia        192.168.1.0/24          scram-sha-256
     ```
4. **Reiniciar el servicio PostgreSQL** (PowerShell como Administrador):
   ```powershell
   Restart-Service postgresql-x64-16
   Get-Service postgresql-x64-16
   ```

---

## Paso 3 — Instalar Servidor API (FastAPI), Firewall y Backups en la PC Principal

1. Ejecutá **`Setup_APP_FARMACIA_2.1.0.exe`** en la PC Principal:
   - En *Tipo de instalación*, elegí: **`PC Principal / Servidor (Cliente + API FastAPI + Scripts PowerShell)`**.
   - En la pantalla *Conexión a la PC Principal*, podés dejar `localhost` (o `192.168.1.100`), puerto `5432`, base `farmacia`, usuario `farmacia`, puerto API `8000`.

2. **Configurar el archivo `.env` del servidor FastAPI:**
   Copiá `C:\Program Files\APP_FARMACIA\api\.env.example` como **`C:\Program Files\APP_FARMACIA\api\.env`** y editá:
   ```ini
   DATABASE_URL=postgresql+psycopg://farmacia:TU_CLAVE_SEGURA_AQUI@127.0.0.1:5432/farmacia
   API_HOST=0.0.0.0
   API_PORT=8000
   AUTO_MIGRATE=1
   # Opcional para proteger la API REST (recomendado cuando conectes Next.js):
   # API_KEY=una_clave_larga_y_aleatoria
   # CORS para el futuro frontend Next.js:
   # CORS_ALLOW_ORIGINS=http://192.168.1.100:3000,http://localhost:3000
   LOG_LEVEL=INFO
   ```

3. **Abrir PowerShell como Administrador** y navegar a los scripts:
   ```powershell
   cd "C:\Program Files\APP_FARMACIA\scripts\windows"
   ```

4. **Configurar Windows Defender Firewall (solo red Privada / LAN):**
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\configure_firewall.ps1 -EnsurePrivateProfile
   ```
   *(Cuando en el futuro levantes Next.js en el puerto 3000, agregá `-IncludeNextJs`.)*

5. **Registrar el servidor FastAPI con arranque automático en Windows 10:**
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\register_api_task.ps1
   ```
   - Registra la tarea `APP_FARMACIA_API` bajo `SYSTEM` (arranca al encender la PC incluso sin abrir sesión y se reinicia automáticamente si falla).
   - Al terminar, verifica `http://127.0.0.1:8000/api/v1/health` (debe responder `status=ok, database=ok`) y aplica automáticamente las migraciones Alembic en PostgreSQL.

6. **Programar backups diarios automáticos de PostgreSQL:**
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\register_backup_task.ps1 `
     -TriggerTime "21:30" `
     -Database "farmacia" `
     -PgUser "farmacia" `
     -PgPassword "TU_CLAVE_SEGURA_AQUI" `
     -BackupDir "C:\Backups\APP_FARMACIA" `
     -RetentionDays 30
   ```
   *(Podés sumar `-MirrorDir "C:\Users\TuUsuario\OneDrive\Backups_Farma"` o una unidad USB para tener copia fuera del disco principal).*

---

## Paso 4 — Instalar las 3 PCs Cliente (Windows 10 UTP y Windows 11 Wi-Fi)

En cada una de las 3 PCs cliente (**no hace falta instalar Python ni PostgreSQL**):

1. Copiá y ejecutá **`Setup_APP_FARMACIA_2.1.0.exe`**.
2. En *Tipo de instalación*, elegí **`PC Cliente (Solo aplicación de escritorio Tkinter)`**.
3. En la pantalla **`Conexión a la PC Principal (Red Local)`**, escribí la IP fija de la PC Principal (ej. **`192.168.1.100`**), puerto `5432`, base `farmacia`, usuario `farmacia`, puerto API `8000`.
   - El instalador guarda `client_defaults.json` junto a `APP_FARMACIA.exe`.
4. Al abrir **`APP_FARMACIA`** por primera vez, se abre el asistente de conexión ya precargado con `192.168.1.100`:
   - Escribí únicamente la **Contraseña** de PostgreSQL.
   - Tocá **Probar conexión BD** → debe confirmar *"Conexión exitosa"*.
   - *(Opcional)* Tocá **Probar API FastAPI** → debe confirmar que llega a `http://192.168.1.100:8000/api/v1/health` (ideal para validar conectividad desde la PC por Wi-Fi con Windows 11).
   - Tocá **Guardar y continuar**.

### Dónde guarda cada PC su configuración y contraseña administrativa
En Windows 10/11 cada PC guarda sus archivos locales en:
```text
%LOCALAPPDATA%\APP_FARMACIA\
├── config.json      # Tema visual + URL de conexión (inmune a OneDrive)
├── auth.json        # Hash scrypt de la contraseña administrativa local de esa PC
└── logs\app.log     # Log rotativo de errores (5 MB x 5 archivos)
```
La primera vez que se intenta entrar a *Actualizar los precios* o *Editar productos* en una PC, el sistema pide definir la contraseña administrativa (también se puede cambiar desde el botón **Configuración** del menú principal).

---

## Paso 5 — Frontend Web Next.js (Mobile-First en Red Local)

El proyecto ya incluye el frontend web completo en la carpeta `web/` (Next.js 15 + TypeScript + Tailwind CSS) con todas las pantallas del POS de escritorio adaptadas a celular, tablet y PC.

1. En la **PC Principal** (con Node.js 20+ instalado), configurá `web/.env.local`:
   ```env
   FASTAPI_INTERNAL_URL=http://127.0.0.1:8000
   # FASTAPI_API_KEY=   (opcional, si activaste API_KEY en FastAPI)
   ```
2. Compilá e iniciá el servidor web en el puerto `3000`:
   ```powershell
   cd web
   npm install
   npm run build
   npm run start
   ```
3. Abrí el puerto `3000` en el firewall de Windows:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\windows\configure_firewall.ps1 -IncludeNextJs
   ```
4. Desde cualquier celular, tablet o PC del local conectado al mismo switch/Wi-Fi, abrí:
   - `http://192.168.1.100:3000` *(reemplazá por la IP fija de tu PC Principal)*.
   - *(Como Next.js reenvía internamente `/api/proxy/*` hacia FastAPI, no requiere configurar CORS desde los celulares.)*

*(Documentación interactiva Swagger de la API disponible en `http://192.168.1.100:8000/docs`.)*

---

## Paso 6 — Importar datos desde la base SQLite anterior (`productos_2027.db`)

Si ya venías usando la versión anterior con SQLite (por ejemplo `productos_2027.db`), podés migrar todos los productos (incluso los de stock negativo) y el historial completo de ventas a PostgreSQL de cualquiera de estas dos formas:

### Opción A — Desde la app de escritorio (1 clic, recomendada)
1. En la **PC Principal** (o cualquier PC conectada a PostgreSQL), abrí `APP_FARMACIA`.
2. Entrá a **Configuración → Base de Datos** y verificá que la URL de PostgreSQL esté cargada (*Probar conexión* OK).
3. Tocá **"Importar desde archivo .db (legacy)..."**, ingresá la contraseña administrativa (si ya configuraste una) y elegí el archivo `productos_2027.db`.
4. Revisá el resumen de productos y ventas detectados y confirmá. La app aplica las migraciones pendientes, importa todo dentro de una única transacción atómica y sincroniza automáticamente las secuencias `SERIAL` de PostgreSQL.

### Opción B — Desde consola / PowerShell (CLI)
```powershell
# 1) Simulación sin escribir cambios (dry-run)
python scripts/import_legacy_sqlite.py productos_2027.db --target "postgresql+psycopg://farmacia:TU_CLAVE@127.0.0.1:5432/farmacia" --dry-run

# 2) Importación real (agregá --replace si la BDD destino ya tenía datos de prueba)
python scripts/import_legacy_sqlite.py productos_2027.db --target "postgresql+psycopg://farmacia:TU_CLAVE@127.0.0.1:5432/farmacia" --replace
```

---

## Paso 7 — Restaurar un Backup y Solución de Problemas Frecuentes

### Restaurar un backup `.dump` en la PC Principal
```powershell
$env:PGPASSWORD = "TU_CLAVE_SEGURA_AQUI"
& "C:\Program Files\PostgreSQL\16\bin\pg_restore.exe" `
  -h 127.0.0.1 -p 5432 -U farmacia -d farmacia --clean --if-exists `
  "C:\Backups\APP_FARMACIA\farmacia_20261201_213000.dump"
```

### Problemas frecuentes en LAN
| Síntoma | Causa probable | Solución |
|---|---|---|
| Las PCs UTP conectan pero la **PC Wi-Fi (Win 11)** no llega a la PC Principal | El Access Point tiene activado **AP Isolation / Client Isolation** o está creando una doble subred NAT | Desactivar *AP Isolation* en el Access Point y verificar que esté en modo **Access Point / Bridge** (no Router) y que la PC Wi-Fi tenga IP en la misma subred `192.168.1.x`. |
| `Error de conexión: connection timeout` desde los clientes | Firewall de la PC Principal en perfil **Público** o IP cambiada por DHCP | Verificar `ipconfig` en la PC Principal y volver a ejecutar `configure_firewall.ps1 -EnsurePrivateProfile`. |
| `no pg_hba.conf entry for host ...` | Falta autorizar la subred en `pg_hba.conf` | Agregar `host farmacia farmacia 192.168.1.0/24 scram-sha-256` en `pg_hba.conf` y ejecutar `Restart-Service postgresql-x64-16`. |
| `APP_FARMACIA` dejó de abrir tras una actualización | Revisar detalle exacto en el log | Abrir `%LOCALAPPDATA%\APP_FARMACIA\logs\app.log`. |
