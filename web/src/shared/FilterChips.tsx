export interface FilterOption<Key extends string> {
  key: Key;
  label: string;
  count: number;
}

/** One-of-many filter buttons, each with the number of rows it keeps. */
export function FilterChips<Key extends string>({ options, selected, onSelect, label }: {
  options: FilterOption<Key>[];
  selected: Key;
  onSelect: (key: Key) => void;
  label: string;
}) {
  return (
    <div className="chips" role="group" aria-label={label}>
      {options.map((option) => (
        <button key={option.key} type="button" className="chip" aria-pressed={option.key === selected} onClick={() => onSelect(option.key)}>
          {option.label} <span className="chip-count">{option.count}</span>
        </button>
      ))}
    </div>
  );
}
