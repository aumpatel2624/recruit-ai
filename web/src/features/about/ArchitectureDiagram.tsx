import { LANES } from "./architecture";

export function ArchitectureDiagram() {
  return (
    <div className="diagram">
      {LANES.map((lane) => (
        <div className="lane" key={lane.name}>
          <h3>{lane.name}</h3>
          <ol>
            {lane.boxes.map((box) => (
              <li key={box.name}>
                <strong>{box.name}</strong>
                <span>{box.does}</span>
                <code>{box.module}</code>
                {box.model && <span className="lane-model">{box.model}</span>}
              </li>
            ))}
          </ol>
        </div>
      ))}
      <p className="diagram-foot">
        Every stage writes a JSON-lines trace. A separate evaluation step is the only code that reads the answer key. A
        build script turns the committed outputs and traces into the static files this React app replays.
      </p>
    </div>
  );
}
