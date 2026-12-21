import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";

function resolveBackendBaseUrl(req: NextRequest): string {
  const customHeader = req.headers.get("x-backend-url")?.trim();
  if (customHeader && /^https?:\/\/[a-zA-Z0-9._:-]+$/.test(customHeader)) {
    return customHeader.replace(/\/+$/, "");
  }
  return (process.env.FASTAPI_INTERNAL_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");
}

async function handleProxy(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
): Promise<NextResponse> {
  const { path } = await context.params;
  const baseUrl = resolveBackendBaseUrl(req);
  const query = req.nextUrl.search;
  const targetUrl = `${baseUrl}/api/v1/${path.join("/")}${query}`;

  const headers = new Headers();
  const contentType = req.headers.get("content-type");
  if (contentType) {
    headers.set("content-type", contentType);
  }
  const clientApiKey = req.headers.get("x-api-key")?.trim();
  const envApiKey = process.env.FASTAPI_API_KEY?.trim();
  if (clientApiKey) {
    headers.set("x-api-key", clientApiKey);
  } else if (envApiKey) {
    headers.set("x-api-key", envApiKey);
  }

  let body: string | undefined;
  if (req.method !== "GET" && req.method !== "HEAD") {
    body = await req.text();
  }

  try {
    const upstream = await fetch(targetUrl, {
      method: req.method,
      headers,
      body,
      cache: "no-store",
    });
    const text = await upstream.text();
    const resHeaders = new Headers();
    const upCt = upstream.headers.get("content-type");
    resHeaders.set("content-type", upCt || "application/json; charset=utf-8");
    return new NextResponse(text, {
      status: upstream.status,
      headers: resHeaders,
    });
  } catch (err) {
    const message = err instanceof Error ? err.message : "Error de red";
    return NextResponse.json(
      {
        detail: `No se pudo conectar con la API FastAPI (${baseUrl}). Verifique que esté corriendo. Detalle: ${message}`,
      },
      { status: 502 }
    );
  }
}

export const GET = handleProxy;
export const POST = handleProxy;
export const PUT = handleProxy;
export const PATCH = handleProxy;
export const DELETE = handleProxy;
