import { useEffect, useState } from "react";
import { api } from "./api.ts";
import AddForm from "./AddForm.tsx";
import Dialog from "./Dialog.tsx";
import { ToastMessage } from "./Toast.tsx";

interface Item {
  id: number;
  text: string;
  done: boolean;
}

type FilterName = "All" | "To do" | "Done";

const FILTERS: Record<FilterName, (item: Item) => boolean> = {
  "All": () => true,
  "To do": (i) => !i.done,
  "Done": (i) => i.done,
};

interface ItemsProps {
  listId: number;
  run: (action: () => Promise<void>) => Promise<boolean>;
  onChange: () => Promise<void>;
  addToast: (text: string, kind: ToastMessage["kind"]) => void;
}

type DialogState =
  | { kind: "edit"; item: Item; value: string }
  | { kind: "delete"; item: Item }
  | { kind: "clear" }
  | null;

export default function Items({ listId, run, onChange, addToast }: ItemsProps) {
  const [items, setItems] = useState<Item[] | null>(null);
  const [filter, setFilter] = useState<FilterName>("All");
  const [dialog, setDialog] = useState<DialogState>(null);
  const [dialogBusy, setDialogBusy] = useState(false);

  const load = async (): Promise<void> => {
    setItems(await api<Item[]>(`lists/${listId}/items/`));
  };

  useEffect(() => {
    run(load);
  }, [listId]);

  // Reset filter when switching lists
  useEffect(() => {
    setFilter("All");
  }, [listId]);

  async function change(
    path: string,
    method: string,
    body?: Record<string, unknown>
  ): Promise<boolean> {
    return run(async () => {
      await api(path, method, body);
      await Promise.all([load(), onChange()]);
    });
  }

  // ---- edit dialog ----
  async function confirmEdit(): Promise<void> {
    if (dialog?.kind !== "edit") return;
    const text = dialog.value.trim();
    if (!text) return;
    setDialogBusy(true);
    const ok = await change(`items/${dialog.item.id}/`, "PATCH", { text });
    setDialogBusy(false);
    setDialog(null);
    if (ok) addToast("Task updated.", "success");
  }

  // ---- delete dialog ----
  async function confirmDelete(): Promise<void> {
    if (dialog?.kind !== "delete") return;
    setDialogBusy(true);
    const ok = await change(`items/${dialog.item.id}/`, "DELETE");
    setDialogBusy(false);
    setDialog(null);
    if (ok) addToast("Task deleted.", "success");
  }

  // ---- clear dialog ----
  async function confirmClear(): Promise<void> {
    if (dialog?.kind !== "clear") return;
    setDialogBusy(true);
    const ok = await change(`lists/${listId}/clear-completed/`, "POST");
    setDialogBusy(false);
    setDialog(null);
    if (ok) addToast("Done tasks cleared.", "success");
  }

  if (!items) return <div className="loading-hint">Loading tasks…</div>;

  const todoCount = items.filter((i) => !i.done).length;
  const doneCount = items.filter((i) => i.done).length;
  const shown = items.filter(FILTERS[filter]);
  const hasDone = doneCount > 0;

  const filterCounts: Record<FilterName, number> = {
    "All": items.length,
    "To do": todoCount,
    "Done": doneCount,
  };

  return (
    <>
      <AddForm
        placeholder="Add a task…"
        buttonLabel="Add"
        maxLength={500}
        onAdd={(text) => change(`lists/${listId}/items/`, "POST", { text })}
      />

      {/* Filters — only shown when list has items */}
      {items.length > 0 && (
        <div className="filters">
          {(Object.keys(FILTERS) as FilterName[]).map((name) => (
            <button
              key={name}
              className={`filter-btn${name === filter ? " filter-btn--active" : ""}`}
              aria-pressed={name === filter}
              onClick={() => setFilter(name)}
            >
              {name}
              <span className="filter-count">{filterCounts[name]}</span>
            </button>
          ))}
          {hasDone && (
            <button
              className="btn-ghost btn-sm btn-danger"
              style={{ marginLeft: "auto" }}
              onClick={() => setDialog({ kind: "clear" })}
            >
              Clear done
            </button>
          )}
        </div>
      )}

      {/* Empty states */}
      {items.length === 0 && (
        <div className="empty-state">
          <div className="empty-state-icon" aria-hidden="true">✓</div>
          <p className="empty-state-heading">Nothing here yet</p>
          <p className="empty-state-sub">Add a task above to get started.</p>
        </div>
      )}

      {items.length > 0 && shown.length === 0 && (
        <div className="empty-state empty-state--filter">
          <p>No {filter.toLowerCase()} tasks.</p>
        </div>
      )}

      {/* Task list */}
      {shown.length > 0 && (
        <ul className="task-list">
          {shown.map((item) => (
            <li key={item.id} className={`task-item${item.done ? " task-item--done" : ""}`}>
              <label className="task-check">
                <input
                  type="checkbox"
                  checked={item.done}
                  onChange={() =>
                    change(`items/${item.id}/`, "PATCH", { done: !item.done })
                  }
                />
                <span className="task-text">{item.text}</span>
              </label>
              <div className="task-actions">
                <button
                  className="btn-ghost btn-xs"
                  onClick={() => setDialog({ kind: "edit", item, value: item.text })}
                  aria-label={`Edit "${item.text}"`}
                >
                  Edit
                </button>
                <button
                  className="btn-ghost btn-xs btn-danger"
                  onClick={() => setDialog({ kind: "delete", item })}
                  aria-label={`Delete "${item.text}"`}
                >
                  Delete
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}

      {/* Edit dialog */}
      {dialog?.kind === "edit" && (
        <Dialog title="Edit task" onClose={() => setDialog(null)}>
          <form onSubmit={(e) => { e.preventDefault(); confirmEdit(); }}>
            <div className="field">
              <label htmlFor="edit-input">Task</label>
              <input
                id="edit-input"
                type="text"
                maxLength={500}
                value={dialog.value}
                autoFocus
                onChange={(e) => setDialog({ ...dialog, value: e.target.value })}
              />
            </div>
            <div className="dialog-actions">
              <button type="button" className="btn-ghost" onClick={() => setDialog(null)} disabled={dialogBusy}>
                Cancel
              </button>
              <button
                type="submit"
                className="btn-primary"
                disabled={dialogBusy || !dialog.value.trim() || dialog.value.trim() === dialog.item.text}
              >
                {dialogBusy ? "Saving…" : "Save"}
              </button>
            </div>
          </form>
        </Dialog>
      )}

      {/* Delete task dialog */}
      {dialog?.kind === "delete" && (
        <Dialog title="Delete task" onClose={() => setDialog(null)}>
          <p className="dialog-body">
            Delete <strong>"{dialog.item.text}"</strong>? This cannot be undone.
          </p>
          <div className="dialog-actions">
            <button className="btn-ghost" onClick={() => setDialog(null)} disabled={dialogBusy}>
              Cancel
            </button>
            <button className="btn-primary btn-destructive" onClick={confirmDelete} disabled={dialogBusy}>
              {dialogBusy ? "Deleting…" : "Delete"}
            </button>
          </div>
        </Dialog>
      )}

      {/* Clear done dialog */}
      {dialog?.kind === "clear" && (
        <Dialog title="Clear done tasks" onClose={() => setDialog(null)}>
          <p className="dialog-body">
            Remove all {doneCount} done task{doneCount !== 1 ? "s" : ""} from this list? This cannot be undone.
          </p>
          <div className="dialog-actions">
            <button className="btn-ghost" onClick={() => setDialog(null)} disabled={dialogBusy}>
              Cancel
            </button>
            <button className="btn-primary btn-destructive" onClick={confirmClear} disabled={dialogBusy}>
              {dialogBusy ? "Clearing…" : "Clear done"}
            </button>
          </div>
        </Dialog>
      )}
    </>
  );
}
