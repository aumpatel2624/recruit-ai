import { useCallback, useEffect, useState } from "react";

const STEP_MS = 900;

/** Reveal the stages of a run one at a time. A run opens fully revealed. */
export function useReplay(total: number) {
  const [shown, setShown] = useState(total);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    if (!playing) return;
    if (shown >= total) {
      setPlaying(false);
      return;
    }
    const timer = setTimeout(() => setShown((n) => n + 1), STEP_MS);
    return () => clearTimeout(timer);
  }, [playing, shown, total]);

  const play = useCallback(() => {
    setShown((n) => (n >= total ? 1 : n));
    setPlaying(true);
  }, [total]);
  const pause = useCallback(() => setPlaying(false), []);
  const stepTo = useCallback((n: number) => {
    setPlaying(false);
    setShown(Math.max(1, Math.min(total, n)));
  }, [total]);

  return { shown, playing, play, pause, stepTo };
}
