"use client";

import React, { useEffect, useState } from "react";
import { Lock, ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import { useAdminAuth, useToast } from "./AppProviders";

export function AdminGate({
  sectionTitle,
  children,
}: {
  sectionTitle: string;
  children: React.ReactNode;
}) {
  const { isAdminUnlocked, unlockAdmin } = useAdminAuth();
  const { showToast } = useToast();

  const [checking, setChecking] = useState(true);
  const [configured, setConfigured] = useState(true);
  const [password, setPassword] = useState("");
  const [confirmPwd, setConfirmPwd] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (isAdminUnlocked) {
      setChecking(false);
      return;
    }
    let mounted = true;
    api
      .authStatus()
      .then((res) => {
        if (mounted) setConfigured(res.configured);
      })
      .catch(() => {
        if (mounted) setConfigured(true);
      })
      .finally(() => {
        if (mounted) setChecking(false);
      });
    return () => {
      mounted = false;
    };
  }, [isAdminUnlocked]);

  if (isAdminUnlocked) {
    return <>{children}</>;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (!configured) {
        if (password.length < 4) {
          setError("La contraseña debe tener al menos 4 caracteres.");
          return;
        }
        if (password !== confirmPwd) {
          setError("Las contraseñas no coinciden.");
          return;
        }
        await api.changeAdminPassword({ new_password: password });
        showToast("Contraseña administrativa configurada.", "success");
        unlockAdmin();
        return;
      }

      const res = await api.verifyAdminPassword(password);
      if (res.valid) {
        showToast("Acceso administrativo concedido.", "success");
        unlockAdmin();
      } else {
        setError("Contraseña incorrecta.");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al verificar contraseña.");
    } finally {
      setSubmitting(false);
    }
  };

  if (checking) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center text-sm text-surface-muted">
        Verificando acceso administrativo...
      </div>
    );
  }

  return (
    <div className="mx-auto mt-6 max-w-md sm:mt-12">
      <div className="card p-6">
        <div className="mb-4 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-primary/15 text-brand-primary">
            {configured ? <Lock className="h-5 w-5" /> : <ShieldCheck className="h-5 w-5" />}
          </div>
          <div>
            <h1 className="text-lg font-bold text-surface-fg">{sectionTitle}</h1>
            <p className="text-xs text-surface-muted">
              {configured
                ? "Sección protegida con contraseña administrativa"
                : "Configure una contraseña administrativa inicial"}
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="mb-1.5 block text-sm font-medium text-surface-fg">
              {configured ? "Contraseña" : "Nueva contraseña (mínimo 4 caracteres)"}
            </label>
            <input
              type="password"
              autoFocus
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="input-field"
              placeholder="Ingrese contraseña..."
            />
          </div>

          {!configured && (
            <div>
              <label className="mb-1.5 block text-sm font-medium text-surface-fg">
                Confirmar contraseña
              </label>
              <input
                type="password"
                required
                value={confirmPwd}
                onChange={(e) => setConfirmPwd(e.target.value)}
                className="input-field"
                placeholder="Repita la contraseña..."
              />
            </div>
          )}

          {error && (
            <p className="rounded-lg bg-brand-danger/15 px-3 py-2 text-xs font-medium text-brand-danger">
              {error}
            </p>
          )}

          <button type="submit" disabled={submitting} className="btn-primary w-full">
            {submitting
              ? "Verificando..."
              : configured
                ? "Ingresar"
                : "Guardar contraseña e ingresar"}
          </button>
        </form>
      </div>
    </div>
  );
}
