"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, KeyRound, Palette, RefreshCw, Server, XCircle } from "lucide-react";
import { api, getStoredClientConfig, saveStoredClientConfig } from "@/lib/api";
import { APP_THEMES, type ThemeName } from "@/lib/themes";
import type { HealthResponse } from "@/lib/types";
import { useTheme, useToast } from "@/components/AppProviders";

export default function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const { showToast } = useToast();

  const [tab, setTab] = useState<"connection" | "security" | "appearance">("connection");

  // Conexión
  const [backendUrl, setBackendUrl] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [checkingHealth, setCheckingHealth] = useState(false);

  // Seguridad
  const [pwdConfigured, setPwdConfigured] = useState(false);
  const [currentPwd, setCurrentPwd] = useState("");
  const [newPwd, setNewPwd] = useState("");
  const [confirmPwd, setConfirmPwd] = useState("");
  const [savingPwd, setSavingPwd] = useState(false);

  const checkHealth = async () => {
    setCheckingHealth(true);
    try {
      const h = await api.health();
      setHealth(h);
      const st = await api.authStatus();
      setPwdConfigured(st.configured);
    } catch (err) {
      setHealth(null);
      showToast(err instanceof Error ? err.message : "No se pudo conectar con la API", "error");
    } finally {
      setCheckingHealth(false);
    }
  };

  useEffect(() => {
    const cfg = getStoredClientConfig();
    setBackendUrl(cfg.backendUrl);
    setApiKey(cfg.apiKey);
    api
      .health()
      .then((h) => setHealth(h))
      .catch(() => setHealth(null));
    api
      .authStatus()
      .then((st) => setPwdConfigured(st.configured))
      .catch(() => {});
  }, []);

  const handleSaveConnection = (e: React.FormEvent) => {
    e.preventDefault();
    saveStoredClientConfig(apiKey, backendUrl);
    showToast("Configuración de conexión guardada en este navegador.", "success");
    checkHealth();
  };

  const handleSavePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (newPwd.length < 4) {
      showToast("La nueva contraseña debe tener al menos 4 caracteres.", "error");
      return;
    }
    if (newPwd !== confirmPwd) {
      showToast("Las contraseñas nuevas no coinciden.", "error");
      return;
    }
    setSavingPwd(true);
    try {
      const res = await api.changeAdminPassword({
        current_password: pwdConfigured ? currentPwd : undefined,
        new_password: newPwd,
      });
      showToast(res.message, "success");
      setPwdConfigured(true);
      setCurrentPwd("");
      setNewPwd("");
      setConfirmPwd("");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al actualizar contraseña", "error");
    } finally {
      setSavingPwd(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <div>
        <h1 className="text-xl font-bold sm:text-2xl">Configuración</h1>
        <p className="text-xs text-surface-muted sm:text-sm">
          Conexión con la API FastAPI, contraseña administrativa compartida y paleta de colores.
        </p>
      </div>

      {/* Selector de pestañas */}
      <div className="grid grid-cols-3 gap-2">
        <button
          type="button"
          onClick={() => setTab("connection")}
          className={`btn text-xs sm:text-sm ${tab === "connection" ? "btn-primary" : "btn-secondary"}`}
        >
          <Server className="h-4 w-4" />
          Conexión
        </button>
        <button
          type="button"
          onClick={() => setTab("security")}
          className={`btn text-xs sm:text-sm ${tab === "security" ? "btn-primary" : "btn-secondary"}`}
        >
          <KeyRound className="h-4 w-4" />
          Seguridad
        </button>
        <button
          type="button"
          onClick={() => setTab("appearance")}
          className={`btn text-xs sm:text-sm ${tab === "appearance" ? "btn-primary" : "btn-secondary"}`}
        >
          <Palette className="h-4 w-4" />
          Apariencia
        </button>
      </div>

      {tab === "connection" && (
        <div className="card space-y-4 p-4 sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-surface-subtle p-3.5">
            <div className="flex items-center gap-2.5">
              {health?.status === "ok" ? (
                <CheckCircle2 className="h-5 w-5 text-brand-success" />
              ) : (
                <XCircle className="h-5 w-5 text-brand-danger" />
              )}
              <div className="text-sm">
                <p className="font-bold">
                  {health?.status === "ok"
                    ? `Conectado a FastAPI v${health.version}`
                    : "Sin conexión con FastAPI"}
                </p>
                <p className="text-xs text-surface-muted">
                  Base de datos: {health?.database ?? "no verificada"}
                </p>
              </div>
            </div>
            <button
              type="button"
              disabled={checkingHealth}
              onClick={checkHealth}
              className="btn-info min-h-[36px] px-3 py-1 text-xs"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${checkingHealth ? "animate-spin" : ""}`} />
              Probar conexión
            </button>
          </div>

          <form onSubmit={handleSaveConnection} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-sm font-semibold">
                URL del servidor FastAPI (opcional)
              </label>
              <input
                type="url"
                value={backendUrl}
                onChange={(e) => setBackendUrl(e.target.value)}
                placeholder="Vacío = usa FASTAPI_INTERNAL_URL del servidor Next.js (http://127.0.0.1:8000)"
                className="input-field"
              />
              <p className="mt-1 text-xs text-surface-muted">
                Normalmente dejalo vacío: el servidor Next.js de la PC Principal reenvía las llamadas
                automáticamente a FastAPI.
              </p>
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-semibold">
                API Key (solo si FastAPI exige X-API-Key)
              </label>
              <input
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="Opcional"
                className="input-field"
              />
            </div>

            <div className="flex justify-end">
              <button type="submit" className="btn-success">
                Guardar conexión
              </button>
            </div>
          </form>
        </div>
      )}

      {tab === "security" && (
        <form onSubmit={handleSavePassword} className="card space-y-4 p-4 sm:p-6">
          <p className="text-sm text-surface-muted">
            {pwdConfigured
              ? "Esta contraseña protege las secciones administrativas (Precios, Editar, Bajas y Movimiento) tanto en escritorio como en web."
              : "Todavía no hay una contraseña administrativa configurada. Creá una ahora."}
          </p>

          {pwdConfigured && (
            <div>
              <label className="mb-1.5 block text-sm font-semibold">Contraseña actual</label>
              <input
                type="password"
                required
                value={currentPwd}
                onChange={(e) => setCurrentPwd(e.target.value)}
                className="input-field"
              />
            </div>
          )}

          <div>
            <label className="mb-1.5 block text-sm font-semibold">
              Nueva contraseña (mín. 4 caracteres)
            </label>
            <input
              type="password"
              required
              minLength={4}
              value={newPwd}
              onChange={(e) => setNewPwd(e.target.value)}
              className="input-field"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-semibold">Confirmar contraseña</label>
            <input
              type="password"
              required
              minLength={4}
              value={confirmPwd}
              onChange={(e) => setConfirmPwd(e.target.value)}
              className="input-field"
            />
          </div>

          <div className="flex justify-end">
            <button type="submit" disabled={savingPwd} className="btn-success">
              {savingPwd ? "Guardando..." : "Guardar contraseña"}
            </button>
          </div>
        </form>
      )}

      {tab === "appearance" && (
        <div className="card space-y-4 p-4 sm:p-6">
          <p className="text-sm text-surface-muted">
            Elegí la paleta de colores de esta pantalla. Incluye tus temas predeterminados{" "}
            <strong>journal_1</strong> y <strong>darkly_1</strong>.
          </p>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {(Object.keys(APP_THEMES) as ThemeName[]).map((id) => {
              const spec = APP_THEMES[id];
              const active = theme === id;
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => {
                    setTheme(id);
                    showToast(`Tema "${spec.label}" aplicado.`, "success");
                  }}
                  className={`rounded-xl border-2 p-4 text-left transition ${
                    active
                      ? "border-brand-primary bg-brand-primary/10"
                      : "border-surface-border bg-surface-subtle hover:border-brand-primary/50"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-bold">{spec.label}</span>
                    <span className="rounded-full bg-surface-card px-2 py-0.5 text-[10px] font-bold uppercase text-surface-muted">
                      {spec.mode === "dark" ? "Oscuro" : "Claro"}
                    </span>
                  </div>
                  <div className="mt-3 flex gap-1.5">
                    {Object.entries(spec.swatches).map(([key, hex]) => (
                      <span
                        key={key}
                        title={`${key}: ${hex}`}
                        className="h-6 w-6 rounded-md border border-black/15"
                        style={{ backgroundColor: hex }}
                      />
                    ))}
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
