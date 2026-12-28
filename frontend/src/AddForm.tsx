import { useState } from "react";

interface AddFormProps {
  label: string;
  button: string;
  maxLength: number;
  onAdd: (value: string) => Promise<boolean>;
}

export default function AddForm({ label, button, maxLength, onAdd }: AddFormProps) {
  const [value, setValue] = useState<string>("");

  async function submit(event: React.FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (value.trim() && (await onAdd(value.trim()))) setValue("");
  }

  return (
    <form className="row" onSubmit={submit}>
      <input
        aria-label={label}
        placeholder={label}
        maxLength={maxLength}
        value={value}
        onChange={(e) => setValue(e.target.value)}
      />
      <button>{button}</button>
    </form>
  );
}
