import type { useReplay } from "./useReplay";

export function ReplayControls({ replay, total }: { replay: ReturnType<typeof useReplay>; total: number }) {
  const { shown, playing, play, pause, stepTo } = replay;
  return (
    <div className="replay-bar" role="group" aria-label="Replay controls">
      <button type="button" className="button button-primary" onClick={playing ? pause : play}>
        {playing ? "Pause" : shown >= total ? "Replay" : "Play"}
      </button>
      <button type="button" className="button" onClick={() => stepTo(shown - 1)} disabled={shown <= 1}>Back</button>
      <button type="button" className="button" onClick={() => stepTo(shown + 1)} disabled={shown >= total}>Next step</button>
      <button type="button" className="button" onClick={() => stepTo(total)} disabled={shown >= total}>Show all</button>
      <input type="range" name="replay-position" min={1} max={total} value={shown} onChange={(e) => stepTo(Number(e.target.value))} aria-label="Replay position" aria-valuetext={`step ${shown} of ${total}`} />
      <span className="replay-count">{shown} of {total} steps</span>
    </div>
  );
}
