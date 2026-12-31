# APP_FARMACIA — Frontend Web (Next.js Mobile-First)

Interfaz web **mobile-first** (y completamente funcional en escritorio) construida con **Next.js 15 (App Router) + TypeScript + Tailwind CSS**, con paridad funcional completa respecto a la aplicación de escritorio Tkinter.

## Requisitos
- Node.js 20+ (probado en Node 22)
- Servidor FastAPI de `APP_FARMACIA` corriendo en la PC Principal (`http://127.0.0.1:8000` por defecto).

## Desarrollo local
```bash
cd web
cp .env.example .env.local
npm install
npm run dev
```
Se expone en `http://0.0.0.0:3000` (accesible desde celulares/tablets en la misma red Wi-Fi vía `http://<IP_PC_PRINCIPAL>:3000`).

## Producción (LAN en la PC Principal)
```bash
cd web
npm install
npm run build
npm run start
```

### Proxy integrado sin problemas de CORS
Todas las llamadas a la API pasan por `/api/proxy/*` (Route Handler server-side), que reenvía a `FASTAPI_INTERNAL_URL` (e inyecta `FASTAPI_API_KEY` si está configurada en `.env.local`), permitiendo operar desde celulares en Wi-Fi sin exponer credenciales ni pelear con CORS.
