import { useId } from 'react'

interface Props<T extends string> {
  label: string
  options: readonly { value: T; text: string }[]
  value: T
  onChange: (value: T) => void
}

/** Native radio group: arrow keys and screen readers work with no extra code. */
export function Segmented<T extends string>({ label, options, value, onChange }: Props<T>) {
  const name = useId()
  const indexFile = options.findIndex((o) => o.value === value)

  return (
    <fieldset
      className="relative grid rounded-xl bg-fill p-0.5"
      style={{ gridTemplateColumns: `repeat(${options.length}, minmax(0, 1fr))` }}
    >
      <legend className="sr-only">{label}</legend>
      <span
        aria-hidden
        className="absolute inset-y-0.5 left-0.5 rounded-[10px] bg-selected shadow-sm transition-transform duration-300 ease-spring"
        style={{
          width: `calc((100% - 4px) / ${options.length})`,
          transform: `translateX(${indexFile * 100}%)`,
        }}
      />
      {options.map((option) => (
        <label
          key={option.value}
          className="relative flex min-h-11 cursor-pointer items-center justify-center rounded-[10px] px-3.5 text-[0.9375rem] font-medium has-focus-visible:outline-3 has-focus-visible:outline-accent"
        >
          <input
            type="radio"
            className="sr-only"
            name={name}
            value={option.value}
            checked={option.value === value}
            onChange={() => onChange(option.value)}
          />
          {option.text}
        </label>
      ))}
    </fieldset>
  )
}
