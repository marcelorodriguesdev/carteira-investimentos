import { useEffect, useState } from 'react'

/** Whole percent typed by hand, beside a slider. `value` is in hundredths (35% = 3500). */
export function PercentField({
  value,
  onChange,
  label,
  disabled,
}: {
  value: number
  onChange: (hundredths: number) => void
  label: string
  disabled?: boolean
}) {
  const [text, setText] = useState(String(value / 100))
  // Follows the slider, unless the field is being cleared to type a new number.
  useEffect(() => setText((t) => (t === '' && value === 0 ? t : String(value / 100))), [value])

  return (
    <span className="flex items-center gap-1">
      <input
        type="text"
        inputMode="numeric"
        aria-label={label}
        className="field w-16 text-right text-title tabular-nums"
        value={text}
        disabled={disabled}
        onFocus={(e) => e.target.select()}
        onChange={(e) => {
          const digits = e.target.value.replace(/\D/g, '').slice(0, 3)
          const number = Math.min(100, Number(digits || 0))
          setText(digits === '' ? '' : String(number))
          onChange(number * 100)
        }}
        onBlur={() => setText(String(value / 100))}
      />
      <span aria-hidden className="text-title">%</span>
    </span>
  )
}
