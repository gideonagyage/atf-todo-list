import { useEffect, useState } from "react";
import { api } from "./api.ts";
import AddForm from "./AddForm.tsx";

interface Item {
  id: number;
  text: string;
  done: boolean;
}

type FilterName = "All" | "Open" | "Done";

const FILTERS: Record<FilterName, (item: Item) => boolean> = {
  All: () => true,
  Open: (i) => !i.done,
  Done: (i) => i.done,
};

interface ItemsProps {
  listId: number;
  run: (action: () => Promise<void>) => Promise<boolean>;
  onChange: () => Promise<void>;
}

export default function Items({ listId, run, onChange }: ItemsProps) {
  const [items, setItems] = useState<Item[] | null>(null);
  const [filter, setFilter] = useState<FilterName>("All");

  const load = async (): Promise<void> => {
    setItems(await api<Item[]>(`lists/${listId}/items/`));
  };

  useEffect(() => {
    run(load);
  }, [listId]);

  const change = (path: string, method: string, body?: Record<string, unknown>): Promise<boolean> =>
    run(async () => {
      await api(path, method, body);
      await Promise.all([load(), onChange()]);
    });

  function edit(item: Item): void {
    const text = window.prompt("Edit item", item.text);
    if (text?.trim()) change(`items/${item.id}/`, "PATCH", { text });
  }

  if (!items) return <p>Loading…</p>;
  const shown = items.filter(FILTERS[filter]);

  return (
    <>
      <AddForm
        label="Add an item"
        button="Add"
        maxLength={500}
        onAdd={(text) => change(`lists/${listId}/items/`, "POST", { text })}
      />
      <div className="row filters">
        {(Object.keys(FILTERS) as FilterName[]).map((name) => (
          <button
            key={name}
            className={name === filter ? "tab active" : "tab"}
            aria-pressed={name === filter}
            onClick={() => setFilter(name)}
          >
            {name}
          </button>
        ))}
        {items.some((i) => i.done) && (
          <button
            className="quiet"
            onClick={() =>
              window.confirm("Remove all done items?") &&
              change(`lists/${listId}/clear-completed/`, "POST")
            }
          >
            Clear done
          </button>
        )}
      </div>
      {shown.length === 0 && <p>Nothing here.</p>}
      <ul>
        {shown.map((item) => (
          <li key={item.id}>
            <label className={item.done ? "done" : ""}>
              <input
                type="checkbox"
                checked={item.done}
                onChange={() => change(`items/${item.id}/`, "PATCH", { done: !item.done })}
              />
              <span>{item.text}</span>
            </label>
            <button
              className="quiet"
              onClick={() => edit(item)}
              aria-label={`Edit ${item.text}`}
            >
              Edit
            </button>
            <button
              className="quiet danger"
              onClick={() =>
                window.confirm("Delete this item?") &&
                change(`items/${item.id}/`, "DELETE")
              }
              aria-label={`Delete ${item.text}`}
            >
              Delete
            </button>
          </li>
        ))}
      </ul>
    </>
  );
}
