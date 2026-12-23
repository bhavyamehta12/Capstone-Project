import { useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { useSearchParams } from "react-router-dom";
import {
  ArrowUp,
  ArrowDown,
  ArrowUpDown,
  Search,
  X,
  Inbox,
} from "lucide-react";
import {
  flexRender,
  getCoreRowModel,
  useReactTable,
} from "@tanstack/react-table";
import { Button } from "@/components/ui/button";
import { label } from "./api";
import { useDesk } from "./hooks";
export { Button };
export function Badge({ value, className = "" }) {
  return (
    <span className={"badge " + value + " " + className}>{label(value)}</span>
  );
}
export function Heading({ title, sub, children }) {
  return (
    <header className="heading">
      <div>
        <h1>{title}</h1>
        <p>{sub}</p>
      </div>
      {children}
    </header>
  );
}
export function Field({ title, options, area, ...props }) {
  return (
    <label>
      {title}
      {options ? (
        <select aria-label={title} {...props}>
          {options.map((o) => (
            <option key={o.value ?? o} value={o.value ?? o}>
              {o.label ?? label(o)}
            </option>
          ))}
        </select>
      ) : area ? (
        <textarea rows="4" {...props} />
      ) : (
        <input {...props} />
      )}
    </label>
  );
}
export function Panel({ title, close, children, wide = false }) {
  const [trigger] = useState(() => document.activeElement);
  return (
    <Dialog.Root
      open
      onOpenChange={(open) => {
        if (!open) close();
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 bg-slate-950/35 z-30" />
        <Dialog.Content
          onCloseAutoFocus={(event) => {
            if (trigger?.isConnected) {
              event.preventDefault();
              requestAnimationFrame(() => {
                if (trigger.isConnected) trigger.focus({ preventScroll: true });
              });
            }
          }}
          aria-describedby={undefined}
          className={wide ? "panel wide" : "panel"}
        >
          <div className="flex items-center justify-between mb-6">
            <Dialog.Title>{title}</Dialog.Title>
            <Dialog.Close aria-label="Close panel">
              <X />
            </Dialog.Close>
          </div>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function Form({ submit, action, children, confirmChange }) {
  const [review, reviewChange] = useState(null);
  async function send(data) {
    setBusy(true);
    setError("");
    try {
      await submit(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  return (
    <form
      onSubmit={async (e) => {
        e.preventDefault();
        if (busy) return;
        const data = Object.fromEntries(new FormData(e.currentTarget));
        if (
          e.currentTarget.querySelector("[role=status], [data-fetch-error]")
        ) {
          setError("Wait for the options to load or retry the request.");
          return;
        }
        const message = confirmChange?.(data, e.currentTarget);
        if (message) reviewChange({ message, data });
        else await send(data);
      }}
    >
      {review && (
        <ConfirmDialog
          message={review.message}
          cancel={() => reviewChange(null)}
          accept={() => {
            reviewChange(null);
            send(review.data);
          }}
        />
      )}
      {children}
      {error && <p role="alert">{error}</p>}
      <Button disabled={busy}>{busy ? "Working…" : action}</Button>
    </form>
  );
}
function ConfirmDialog({ message, accept, cancel }) {
  return (
    <Dialog.Root
      open
      onOpenChange={(v) => {
        if (!v) cancel();
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 bg-slate-950/40 z-50" />
        <Dialog.Content className="confirm card stack">
          <Dialog.Title>Review change</Dialog.Title>
          <Dialog.Description>{message}</Dialog.Description>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={cancel}>
              Cancel
            </Button>
            <Button onClick={accept}>Confirm</Button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function Result({ state, children }) {
  const { refresh } = useDesk();
  if (state.error)
    return (
      <div className="card p-6" data-fetch-error>
        <p role="alert">{state.error.message}</p>
        <Button onClick={() => refresh()}>Retry</Button>
      </div>
    );
  if (!state.data)
    return (
      <div className="card p-6 animate-pulse" role="status">
        <span className="sr-only">Loading…</span>
        <div className="skeleton" />
      </div>
    );
  return children(state.data);
}
function DataCell({ row, column, getValue }) {
  const render = column.columnDef.meta.render;
  return render ? render(row.original) : getValue();
}
export function Table({ columns, rows, filtered, sort, rowActions, emptyMessage }) {
  const [params] = useSearchParams();
  const order = params.get("sort") || (sort ? "tag" : "");
  const direction = (key) =>
    !key || !sort
      ? undefined
      : order === key
        ? "ascending"
        : order === "-" + key
          ? "descending"
          : undefined;
  const table = useReactTable({
    data: rows,
    columns: columns.map(([header, key, render]) => ({
      id: header,
      header,
      accessorKey: key,
      cell: DataCell,
      meta: { render },
    })),
    getRowId: (row, index) => String(row.id ?? row.request ?? index),
    getCoreRowModel: getCoreRowModel(),
  });
  if (!rows.length)
    return (
      <div className="empty-state">
        <Inbox className="mx-auto mb-4 text-slate-400" />
        <p>{emptyMessage || (filtered ? "No matches. Try clearing your filters." : "Nothing here yet.")}</p>
      </div>
    );
  return (
    <div className="tablebox">
      <table className="data-table">
        <thead>
          <tr>
            {table.getHeaderGroups()[0].headers.map((h, i) => (
              <th key={h.id} aria-sort={direction(columns[i][1])} scope="col">
                {sort && columns[i][1] ? (
                  <button
                    className="sort-btn flex gap-1.5 items-center text-left"
                    onClick={() => sort(columns[i][1])}
                  >
                    {h.id}
                    {direction(columns[i][1]) === "ascending" ? (
                      <ArrowUp size={13} className="sort-icon" />
                    ) : direction(columns[i][1]) ? (
                      <ArrowDown size={13} className="sort-icon" />
                    ) : (
                      <ArrowUpDown size={13} className="sort-icon sort-icon-neutral" />
                    )}
                  </button>
                ) : (
                  h.id
                )}
              </th>
            ))}
            {rowActions && <th scope="col" className="actions-col" />}
          </tr>
        </thead>
        <tbody>
          {table.getRowModel().rows.map((row, rowIdx) => (
            <tr key={row.id} className={rowIdx % 2 === 0 ? "even" : "odd"}>
              {row.getVisibleCells().map((c) => (
                <td key={c.id} data-label={c.column.id}>
                  {flexRender(c.column.columnDef.cell, c.getContext())}
                </td>
              ))}
              {rowActions && (
                <td className="actions-cell">
                  {rowActions(row.original)}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Toolbar({ title, params, set, children }) {
  return (
    <div className="toolbar">
      <label className="search">
        <Search size={17} />
        <input
          aria-label={"Search " + title}
          placeholder={"Search " + title + "…"}
          value={params.get("q") || ""}
          onChange={(e) => set("q", e.target.value)}
        />
      </label>
      {children}
      {[...params].some(([k]) => k !== "number") && (
        <Button variant="ghost" onClick={() => set(null)}>
          Clear filters
        </Button>
      )}
    </div>
  );
}
export function Pager({ data, set, size = 12 }) {
  return (
    <footer>
      <span>
        {data.total
          ? (data.page - 1) * size +
            1 +
            "–" +
            ((data.page - 1) * size + data.items.length) +
            " of " +
            data.total
          : "0 results"}
      </span>
      {(data.total > size || data.page > 1) && (
        <div className="flex gap-2">
          <Button
            variant="secondary"
            disabled={data.page <= 1}
            onClick={() => set("number", data.page - 1)}
          >
            Previous
          </Button>
          <Button
            variant="secondary"
            disabled={data.page * size >= data.total}
            onClick={() => set("number", data.page + 1)}
          >
            Next
          </Button>
        </div>
      )}
    </footer>
  );
}
