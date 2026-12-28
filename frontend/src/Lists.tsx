import { useEffect, useState } from "react";
import { api } from "./api.ts";
import Items from "./Items.tsx";
import AddForm from "./AddForm.tsx";

interface List {
  id: number;
  name: string;
  open_count: number;
}

interface ListsProps {
  onSignedOut: () => void;
}

export default function Lists({ onSignedOut }: ListsProps) {
  const [lists, setLists] = useState<List[] | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [error, setError] = useState<string>("");

  // Runs an API action and shows any error. Returns true on success.
  async function run(action: () => Promise<void>): Promise<boolean> {
    try {
      setError("");
      await action();
      return true;
    } catch (e) {
      if (e instanceof Error && (e as { status?: number }).status === 403) onSignedOut();
      else setError(e instanceof Error ? e.message : "An error occurred.");
      return false;
    }
  }

  const refresh = async (): Promise<void> => {
    setLists(await api<List[]>("lists/"));
  };

  useEffect(() => {
    run(refresh);
  }, []);

  const current = lists?.find((l) => l.id === selected) ?? lists?.[0];

  const create = (name: string): Promise<boolean> =>
    run(async () => {
      const list = await api<List>("lists/", "POST", { name });
      setSelected(list.id);
      await refresh();
    });

  function rename(list: List): void {
    const name = window.prompt("New name for this list", list.name);
    if (name?.trim())
      run(async () => {
        await api(`lists/${list.id}/`, "PATCH", { name });
        await refresh();
      });
  }

  function remove(list: List): void {
    if (window.confirm(`Delete "${list.name}" and everything in it?`))
      run(async () => {
        await api(`lists/${list.id}/`, "DELETE");
        await refresh();
      });
  }

  if (!lists)
    return (
      <p className={error ? "error" : ""}>{error || "Loading your lists…"}</p>
    );

  return (
    <>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <AddForm
        label="New list name"
        button="Create list"
        maxLength={100}
        onAdd={create}
      />
      {lists.length === 0 ? (
        <p>No lists yet. Type a name above to create your first one.</p>
      ) : (
        <nav aria-label="Your lists">
          {lists.map((l) => (
            <button
              key={l.id}
              className={l.id === current?.id ? "tab active" : "tab"}
              onClick={() => setSelected(l.id)}
            >
              {l.name} <span aria-label={`${l.open_count} open`}>{l.open_count}</span>
            </button>
          ))}
        </nav>
      )}
      {current && (
        <section className="card">
          <div className="row">
            <h2>{current.name}</h2>
            <button className="quiet" onClick={() => rename(current)}>
              Rename
            </button>
            <button className="quiet danger" onClick={() => remove(current)}>
              Delete list
            </button>
          </div>
          <p>{current.open_count} open</p>
          <Items key={current.id} listId={current.id} run={run} onChange={refresh} />
        </section>
      )}
    </>
  );
}
