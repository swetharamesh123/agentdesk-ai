"use client";

import { useCallback, useEffect, useState } from "react";
import { getToken, setToken } from "@/lib/api";

export function useAuth() {
  const [token, setTokenState] = useState<string | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const sync = () => {
      setTokenState(getToken());
      setReady(true);
    };
    sync();
    window.addEventListener("agentdesk-auth-change", sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener("agentdesk-auth-change", sync);
      window.removeEventListener("storage", sync);
    };
  }, []);

  const logout = useCallback(() => setToken(null), []);
  return { token, isLoggedIn: Boolean(token), ready, logout };
}
