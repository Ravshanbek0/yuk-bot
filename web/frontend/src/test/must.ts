/** The value, or a failure that says what was missing: for `array[0]` under noUncheckedIndexedAccess. */
export function must<T>(value: T | null | undefined, what = "value"): T {
  if (value === null || value === undefined)
    throw new Error(`Expected a ${what}, got ${String(value)}`);
  return value;
}
