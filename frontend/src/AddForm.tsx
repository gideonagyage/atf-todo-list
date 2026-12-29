import { useRef, useState } from "react";

interface AddFormProps {
  placeholder: string;
  buttonLabel: string;
  maxLength: number;
  onAdd: (value: string) => Promise<boolean>;
}

export default function AddForm({ placeholder, buttonLabel, maxLength, onAdd }: AddFormProps) {
  const [value, setValue] = useState<string>("");
  const [busy, setBusy] = useState<boolean>(false);
  const inputRef = useRef<HTMLInputElement>(null);

  async function submit(event: React.FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    const trimmed = value.trim();
    if (!trimmed) return;
    setBusy(true);
    const ok = await onAdd(trimmed);
    setBusy(false);
    if (ok) {
      setValue("");
      inputRef.current?.focus();
    }
  }

  return (
    <form className="add-form" onSubmit={submit}>
      <input
        ref={inputRef}
        aria-label={placeholder}
        placeholder={placeholder}
        maxLength={maxLength}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        disabled={busy}
      />
      <button type="submit" className="btn-primary" disabled={busy || !value.trim()}>
        {buttonLabel}
      </button>
    </form>
  );
}
