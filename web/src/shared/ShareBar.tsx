import { percent } from "../format/formatValues";

/** A share of a whole as a track and its figure. `weak` draws it in the warning hue. */
export function ShareBar({ share, text, weak = false }: { share: number; text?: string; weak?: boolean }) {
  return (
    <span className={`share ${weak ? "share-weak" : ""}`}>
      <span className="share-track" aria-hidden="true">
        <span className="share-fill" style={{ width: `${Math.max(0, Math.min(1, share)) * 100}%` }} />
      </span>
      <span className="share-text">{text ?? percent(share)}</span>
    </span>
  );
}
