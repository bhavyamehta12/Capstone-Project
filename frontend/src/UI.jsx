import { useRef, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { useSearchParams, Link } from "react-router-dom";
import {
  ArrowUp,
  ArrowDown,
  ArrowUpDown,
  ArrowUpRight,
  Search,
  X,
  Inbox,
  AlertTriangle,
  Loader2,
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
export function Badge({ value }) {
  return <span className={"badge " + value}>{label(value)}</span>;
}
export function Heading({ title, sub, eyebrow, children }) {
  return (
    <header className="heading">
      <div>
        {eyebrow && <small className="eyebrow">{eyebrow}</small>}
        <h1>{title}</h1>
        {sub && <p>{sub}</p>}
      </div>
      {children}
    </header>
  );
}
export function Field({ title, options, area, hint, invalid, ...props }) {
  return (
    <label>
      {title}
      {options ? (
        <select aria-label={title} aria-invalid={invalid || undefined} {...props}>
          {options.map((o) => (
            <option key={o.value ?? o} value={o.value ?? o}>
              {o.label ?? label(o)}
            </option>
          ))}
        </select>
      ) : area ? (
        <textarea rows="4" aria-invalid={invalid || undefined} {...props} />
      ) : (
        <input aria-invalid={invalid || undefined} {...props} />
      )}
      {hint && <span className="field-hint">{hint}</span>}
      {invalid && <span className="field-error" role="alert">{invalid}</span>}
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
  const submitting = useRef(false);
  async function send(data) {
    if (submitting.current) return;
    submitting.current = true;
    setBusy(true);
    setError("");
    try {
      await submit(data);
    } catch (e) {
      setError(e.message);
    } finally {
      submitting.current = false;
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
      <div className="error-state" data-fetch-error>
        <p role="alert" className="flex items-center gap-2 font-semibold">
          <AlertTriangle size={18} /> {state.error.message}
        </p>
        <Button onClick={() => refresh()}>
          <Loader2 size={15} /> Retry
        </Button>
      </div>
    );
  if (!state.data)
    return (
      <div className="loading-state" role="status">
        <span className="sr-only">Loading…</span>
        <span className="spinner" aria-hidden="true" />
      </div>
    );
  return children(state.data);
}
export function Stat({ label, value, hint, icon: Icon, tone = "", to }) {
  const content = (
    <>
      <span className={"tile stat-side " + tone}>
        {Icon && <Icon size={20} />}
      </span>
      <span className="stat-body">
        <span className="stat-label">{label}</span>
        <span className="stat-value">{value}</span>
        {hint && <span className="stat-hint">{hint}</span>}
      </span>
      {to && (
        <ArrowUpRight size={16} className="mt-1 text-slate-400" aria-hidden="true" />
      )}
    </>
  );
  const className = "card stat " + (tone ? "stat--" + tone : "");
  return to ? (
    <Link className="stat-link" to={to}>
      <div className={className}>{content}</div>
    </Link>
  ) : (
    <div className={className}>{content}</div>
  );
}
export function EmptyState({ title, text, action, icon: Icon = Inbox }) {
  return (
    <div className="empty-state">
      <span className="empty-icon">
        <Icon size={24} />
      </span>
      <span className="empty-title">{title}</span>
      {text && <span className="empty-text">{text}</span>}
      {action}
    </div>
  );
}
export function ErrorState({ message, onRetry }) {
  return (
    <div className="error-state" role="alert">
      <p className="flex items-center gap-2 font-semibold">
        <AlertTriangle size={18} /> {message}
      </p>
      {onRetry && <Button onClick={onRetry}>Retry</Button>}
    </div>
  );
}
export function LoadingState({ label = "Loading…" }) {
  return (
    <div className="loading-state" role="status">
      <span className="sr-only">{label}</span>
      <span className="spinner" aria-hidden="true" />
    </div>
  );
}
function DataCell({ row, column, getValue }) {
  const render = column.columnDef.meta.render;
  return render ? render(row.original) : getValue();
}
export function Table({ columns, rows, filtered, sort }) {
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
      <div className="p-10 text-center">
        <Inbox className="mx-auto mb-3 text-slate-400" />
        {filtered
          ? "No matches. Try clearing your filters."
          : "Nothing here yet."}
      </div>
    );
  return (
    <div className="tablebox">
      <table>
        <thead>
          <tr>
            {table.getHeaderGroups()[0].headers.map((h, i) => (
              <th key={h.id} aria-sort={direction(columns[i][1])}>
                {sort && columns[i][1] ? (
                  <button
                    className="flex gap-1 items-center"
                    onClick={() => sort(columns[i][1])}
                  >
                    {h.id}
                    {direction(columns[i][1]) === "ascending" ? (
                      <ArrowUp size={14} />
                    ) : direction(columns[i][1]) ? (
                      <ArrowDown size={14} />
                    ) : (
                      <ArrowUpDown size={14} />
                    )}
                  </button>
                ) : (
                  h.id
                )}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {table.getRowModel().rows.map((row) => (
            <tr key={row.id}>
              {row.getVisibleCells().map((c) => (
                <td key={c.id} data-label={c.column.id}>
                  {flexRender(c.column.columnDef.cell, c.getContext())}
                </td>
              ))}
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
