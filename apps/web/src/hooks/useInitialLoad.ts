"use client";

import { useEffect } from "react";

/**
 * Runs an async data load once on mount (and when the loader identity changes).
 * This is the sanctioned "synchronise with an external system" effect: the
 * loader fetches from the API and sets state from the async callback.
 */
export function useInitialLoad(load: () => Promise<void>) {
  useEffect(() => {
    let cancelled = false;
    void (async () => {
      if (!cancelled) await load();
    })();
    return () => {
      cancelled = true;
    };
  }, [load]);
}
