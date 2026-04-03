import { useEffect, useState, type DependencyList } from 'react';


// ── Types ─────────────────────────────────────────────────────────────────────

interface AsyncState<T> {
  /** The resolved value, or null while loading / on error. */
  data: T | null;
  /** True while the async function is in flight. */
  loading: boolean;
  /** Error message if the async function rejected, otherwise null. */
  error: string | null;
}


// ── Hook ──────────────────────────────────────────────────────────────────────

/**
 * Thin wrapper around a one-shot async fetch.
 *
 * Manages loading, data, and error state. Cancels the in-flight request
 * (via an `active` flag) when the component unmounts or `deps` change,
 * so stale responses never overwrite newer ones.
 *
 * Re-fetches whenever any value in `deps` changes — the same rules as
 * useEffect's dependency array.
 *
 * @example
 *   const { data, loading, error } = useAsync(() => fetchVideos(), []);
 */
export function useAsync<T>(
  fn: () => Promise<T>,
  deps: DependencyList,
): AsyncState<T> {
  const [state, setState] = useState<AsyncState<T>>({
    data: null,
    loading: true,
    error: null,
  });

  useEffect(() => {
    let active = true;

    setState({ data: null, loading: true, error: null });

    fn()
      .then((data) => {
        if (active) {
          setState({ data, loading: false, error: null });
        }
      })
      .catch((err: unknown) => {
        if (active) {
          const message = err instanceof Error ? err.message : 'Request failed';
          setState({ data: null, loading: false, error: message });
        }
      });

    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return state;
}
