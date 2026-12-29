import { useEffect, useState, useCallback, useRef } from "react";
import { api } from "./api.ts";
import Items from "./Items.tsx";
import AddForm from "./AddForm.tsx";
import Dialog from "./Dialog.tsx";
import ThemeSwitch from "./ThemeSwitch.tsx";
import { ToastMessage } from "./Toast.tsx";
import { useIsMobile } from "./useIsMobile.ts";
import { ColorScheme } from "./useDarkMode.ts";

interface List {
  id: number;
  name: string;
  open_count: number;
}

interface ListsProps {
  onSignedOut: () => void;
  addToast: (text: string, kind: ToastMessage["kind"]) => void;
  scheme: ColorScheme;
  setScheme: (s: ColorScheme) => void;
  onSignOut: () => void;
}

type DialogState =
  | { kind: "rename"; list: List; value: string }
  | { kind: "delete"; list: List }
  | null;

function readHistoryListId(): number | null {
  try {
    const s = history.state as { listId?: number | null } | null;
    return s?.listId ?? null;
  } catch {
    return null;
  }
}

export default function Lists({ onSignedOut, addToast, scheme, setScheme }: ListsProps) {
  const isMobile = useIsMobile();
  const [lists, setLists] = useState<List[] | null>(null);
  const [selected, setSelected] = useState<number | null>(readHistoryListId);
  const [dialog, setDialog] = useState<DialogState>(null);
  const [dialogBusy, setDialogBusy] = useState(false);
  const isFirstRender = useRef(true);

  // ---- error / auth guard ----
  async function run(action: () => Promise<void>): Promise<boolean> {
    try {
      await action();
      return true;
    } catch (e) {
      if (e instanceof Error && (e as { status?: number }).status === 403) {
        onSignedOut();
      } else {
        addToast(e instanceof Error ? e.message : "Something went wrong.", "error");
      }
      return false;
    }
  }

  const refresh = async (): Promise<void> => {
    const data = await api<List[]>("lists/");
    setLists(data);
  };

  useEffect(() => { run(refresh); }, []);

  useEffect(() => {
    history.replaceState({ listId: selected }, "");
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const navigate = useCallback((listId: number | null) => {
    setSelected(listId);
    history.pushState({ listId }, "");
  }, []);

  useEffect(() => {
    function onPop(e: PopStateEvent) {
      const s = e.state as { listId?: number | null; drawerOpen?: boolean } | null;
      // Ignore drawer-open entries — MobileMenu handles those.
      if (s?.drawerOpen) return;
      setSelected(s?.listId ?? null);
    }
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  useEffect(() => {
    if (isFirstRender.current) { isFirstRender.current = false; return; }
    const cur = (history.state as { listId?: number | null })?.listId;
    if (cur !== selected) history.replaceState({ listId: selected }, "");
  }, [selected]);

  const current: List | null = lists
    ? (lists.find((l) => l.id === selected) ?? null)
    : null;

  const showDetail = selected !== null && current !== null;

  // ---- create ----
  const create = (name: string): Promise<boolean> =>
    run(async () => {
      const list = await api<List>("lists/", "POST", { name });
      await refresh();
      navigate(list.id);
      addToast(`"${list.name}" created.`, "success");
    });

  // ---- rename dialog ----
  function openRename(list: List): void {
    setDialog({ kind: "rename", list, value: list.name });
  }

  async function confirmRename(): Promise<void> {
    if (dialog?.kind !== "rename") return;
    const name = dialog.value.trim();
    if (!name) return;
    setDialogBusy(true);
    await run(async () => {
      await api(`lists/${dialog.list.id}/`, "PATCH", { name });
      await refresh();
      addToast("List renamed.", "success");
    });
    setDialogBusy(false);
    setDialog(null);
  }

  // ---- delete dialog ----
  function openDelete(list: List): void {
    setDialog({ kind: "delete", list });
  }

  async function confirmDelete(): Promise<void> {
    if (dialog?.kind !== "delete") return;
    setDialogBusy(true);
    await run(async () => {
      await api(`lists/${dialog.list.id}/`, "DELETE");
      await refresh();
      addToast(`"${dialog.list.name}" deleted.`, "success");
      history.replaceState({ listId: null }, "");
      setSelected(null);
    });
    setDialogBusy(false);
    setDialog(null);
  }

  // ---- shared items panel (rendered exactly once) ----
  const itemsPanel = current ? (
    <>
      <div className="panel-header">
        <h2 className="panel-title">{current.name}</h2>
        <div className="panel-actions">
          <button className="btn-ghost btn-sm" onClick={() => openRename(current)}>
            Rename
          </button>
          <button className="btn-ghost btn-sm btn-danger" onClick={() => openDelete(current)}>
            Delete list
          </button>
        </div>
      </div>
      <Items
        key={current.id}
        listId={current.id}
        run={run}
        onChange={refresh}
        addToast={addToast}
      />
    </>
  ) : null;

  if (!lists) {
    return <div className="loading-hint">Loading your lists…</div>;
  }

  return (
    <div className="workspace">

      {/* ================================================================
          DESKTOP sidebar — fixed height, only list-nav scrolls
          ================================================================ */}
      <aside className="sidebar">
        {/* Top: heading + create form + list nav (scrollable) */}
        <div className="sidebar-scroll">
          <div className="sidebar-header">
            <h2 className="sidebar-title">My lists</h2>
          </div>
          <AddForm
            placeholder="New list name"
            buttonLabel="Create"
            maxLength={100}
            onAdd={create}
          />
          {lists.length === 0 ? (
            <div className="empty-state empty-state--sidebar">
              <p>No lists yet.</p>
              <p>Type a name above to create your first one.</p>
            </div>
          ) : (
            <nav className="list-nav" aria-label="Your lists">
              {lists.map((l) => (
                <button
                  key={l.id}
                  className={`list-nav-item${l.id === (current?.id ?? -1) ? " list-nav-item--active" : ""}`}
                  onClick={() => navigate(l.id)}
                >
                  <span className="list-nav-name">{l.name}</span>
                  <span className="list-nav-badge" aria-label={`${l.open_count} open`}>
                    {l.open_count}
                  </span>
                </button>
              ))}
            </nav>
          )}
        </div>

        {/* Bottom: theme switch — always visible, never scrolls away */}
        <div className="sidebar-footer">
          <span className="sidebar-footer-label">Theme</span>
          <ThemeSwitch scheme={scheme} setScheme={setScheme} full />
        </div>
      </aside>

      {/* ================================================================
          DESKTOP main panel
          ================================================================ */}
      <section className="panel">
        {!isMobile ? (
          itemsPanel ?? (
            <div className="empty-state empty-state--panel">
              <div className="empty-state-icon" aria-hidden="true">📋</div>
              <p className="empty-state-heading">Select a list to get started</p>
              <p className="empty-state-sub">
                Create a list on the left, then add your tasks here.
              </p>
            </div>
          )
        ) : null}
      </section>

      {/* ================================================================
          MOBILE Screen 1 — My Lists
          ================================================================ */}
      <div className="mobile-screen mobile-screen--lists" aria-hidden={showDetail}>
        <div className="mobile-screen-inner">
          <h2 className="mobile-screen-heading">My lists</h2>
          <AddForm
            placeholder="New list name"
            buttonLabel="Create"
            maxLength={100}
            onAdd={create}
          />
          {lists.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-icon" aria-hidden="true">📋</div>
              <p className="empty-state-heading">No lists yet.</p>
              <p className="empty-state-sub">Create your first one above.</p>
            </div>
          ) : (
            <ul className="mobile-list-cards" aria-label="Your lists">
              {lists.map((l) => (
                <li key={l.id}>
                  <button className="mobile-list-card" onClick={() => navigate(l.id)}>
                    <span className="mobile-list-card-name">{l.name}</span>
                    <span className="mobile-list-card-meta">
                      <span className="mobile-list-card-count">
                        {l.open_count} task{l.open_count !== 1 ? "s" : ""} left
                      </span>
                      <span className="mobile-list-card-arrow" aria-hidden="true">›</span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* ================================================================
          MOBILE Screen 2 — List detail
          ================================================================ */}
      <div
        className={`mobile-screen mobile-screen--detail${showDetail ? " mobile-screen--visible" : ""}`}
        aria-hidden={!showDetail}
      >
        {isMobile && current && (
          <div className="mobile-screen-inner">
            <button className="mobile-back-btn" onClick={() => history.back()}>
              <span aria-hidden="true">‹</span> My Lists
            </button>
            {itemsPanel}
          </div>
        )}
      </div>

      {/* Rename dialog */}
      {dialog?.kind === "rename" && (
        <Dialog title="Rename list" onClose={() => setDialog(null)}>
          <form onSubmit={(e) => { e.preventDefault(); confirmRename(); }}>
            <div className="field">
              <label htmlFor="rename-input">New name</label>
              <input
                id="rename-input"
                type="text"
                maxLength={100}
                value={dialog.value}
                autoFocus
                onChange={(e) => setDialog({ ...dialog, value: e.target.value })}
              />
            </div>
            <div className="dialog-actions">
              <button type="button" className="btn-ghost"
                onClick={() => setDialog(null)} disabled={dialogBusy}>
                Cancel
              </button>
              <button
                type="submit"
                className="btn-primary"
                disabled={dialogBusy || !dialog.value.trim() || dialog.value.trim() === dialog.list.name}
              >
                {dialogBusy ? "Saving…" : "Save"}
              </button>
            </div>
          </form>
        </Dialog>
      )}

      {/* Delete dialog */}
      {dialog?.kind === "delete" && (
        <Dialog title="Delete list" onClose={() => setDialog(null)}>
          <p className="dialog-body">
            Delete <strong>"{dialog.list.name}"</strong> and all its tasks? This cannot be undone.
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
    </div>
  );
}
