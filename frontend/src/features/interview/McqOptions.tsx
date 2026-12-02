interface Props {
  options: string[];
  selected: string;
  onSelect: (value: string) => void;
  disabled: boolean;
}

export default function McqOptions({ options, selected, onSelect, disabled }: Props) {
  const move = (delta: number, from: number) => {
    const current = selected === "" ? from : Number(selected);
    const next = (current + delta + options.length) % options.length;
    onSelect(String(next));
  };
  return (
    <div
      role="radiogroup"
      aria-label="Answer options"
      data-testid="mcq-options"
      tabIndex={0}
      className="grid gap-2 outline-none"
      onKeyDown={(e) => {
        if (disabled || options.length === 0) return;
        const raw = (e.target as HTMLInputElement).value;
        const from = raw === undefined || raw === "" ? -1 : Number(raw);
        if (e.key === "ArrowDown" || e.key === "ArrowRight") {
          e.preventDefault();
          move(1, Number.isNaN(from) ? -1 : from);
        } else if (e.key === "ArrowUp" || e.key === "ArrowLeft") {
          e.preventDefault();
          move(-1, Number.isNaN(from) ? 0 : from);
        }
      }}
    >
      {options.map((option, index) => {
        const value = String(index);
        const checked = selected === value;
        return (
          <label
            key={option}
            data-testid={`mcq-option-${index}`}
            className={`flex cursor-pointer items-start gap-3 rounded-lg border px-4 py-3 text-sm ${
              checked ? "border-accent bg-accent-soft" : "border-stone-200 bg-surface"
            }`}
          >
            <input
              type="radio"
              name="mcq"
              value={value}
              checked={checked}
              disabled={disabled}
              onChange={() => onSelect(value)}
              className="mt-1"
            />
            <span>{option}</span>
          </label>
        );
      })}
    </div>
  );
}
