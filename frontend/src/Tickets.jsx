import { serviceLevel } from "./time";
import Actions from "./Actions";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Plus, Inbox } from "lucide-react";
import { useDesk, useList, useData } from "./hooks";
import { api, label, date } from "./api";
import {
  Panel,
  Form,
  Field,
  Button,
  Heading,
  Toolbar,
  Badge,
  Table,
  Result,
  Pager,
  EmptyState,
} from "./UI";
import { Device } from "./Inventory";
const priorities = ["CRITICAL", "HIGH", "MEDIUM", "LOW"];
export function Report({ close, asset }) {
  const [rule, preview] = useState(null),
    [title, titleSet] = useState(""),
    [description, describe] = useState("");
  const { me, refresh } = useDesk();
  const [, setQuery] = useSearchParams();
  const staff = me.role !== "EMPLOYEE";
  const [delegate, setDelegate] = useState(false);
  const items = useData(staff ? null : "/assets?size=100");

  useEffect(() => {
    let alive = true;
    const handle = setTimeout(() => {
      if (title.trim() && description.trim())
        api("/tickets/preview", "POST", { title, description })
          .then((r) => {
            if (alive) preview(r);
          })
          .catch(() => {
            if (alive) preview(null);
          });
      else preview(null);
    }, 300);
    return () => {
      alive = false;
      clearTimeout(handle);
    };
  }, [title, description]);
  return (
    <Panel title={staff ? "New ticket" : "Report a problem"} close={close}>
      <Form
        action="Submit ticket"
        submit={async (d) => {
          if (!d.asset_id) delete d.asset_id;
          const t = await api("/tickets", "POST", d);
          close();
          if (staff) setQuery({ q: t.code }, { replace: true });
          refresh(t.code + " submitted");
        }}
      >
        <Field
          name="title"
          title="Subject"
          required
          value={title}
          maxLength={100}
          onChange={(e) => titleSet(e.target.value)}
          placeholder="What happened?"
        />
        <small>{title.length} / 100 characters</small>
        {staff ? (
          <>
            <Field
              title="Requester"
              value={delegate ? "employee" : "self"}
              onChange={(e) => setDelegate(e.target.value === "employee")}
              options={[
                { value: "self", label: "Myself · " + me.name },
                { value: "employee", label: "On behalf of an employee" },
              ]}
            />
            {delegate && (
              <Field
                name="requester_code"
                title="Employee ID"
                placeholder="EMP-102"
                required
                maxLength={100}
              />
            )}
          </>
        ) : (
          <Result state={items}>
            {(d) => (
              <Field
                title="Equipment (optional)"
                name="asset_id"
                defaultValue={asset || ""}
                options={[
                  { value: "", label: "No device involved" },
                  ...d.items.map((i) => ({
                    value: i.id,
                    label: i.tag + " · " + i.model,
                  })),
                ]}
              />
            )}
          </Result>
        )}
        <Field
          maxLength={5000}
          name="description"
          title="Description"
          area
          required
          value={description}
          hint={description.length + " / 5000 characters"}
          onChange={(e) => describe(e.target.value)}
          placeholder="What did you try? What did you see?"
        />
        {rule && (
          <section
            className="bg-blue-50 p-4 rounded-lg text-sm"
            aria-live="polite"
          >
            {rule.category} <Badge value={rule.priority} />
            <p>{rule.explanation}</p>
          </section>
        )}
      </Form>
    </Panel>
  );
}
export function TicketDetails({ id, close }) {
  const state = useData("/tickets/" + id);
  return (
    <Panel wide title={state.data?.code || "Ticket details"} close={close}>
      <Result state={state}>
        {(t) => (
          <div className="split ticketSplit">
            <section className="stack">
              <h2>{t.title}</h2>
              <div className="flex flex-wrap gap-2 items-center">
                <Badge value={t.status} />
                <Badge value={t.priority} />
                {t.category}
              </div>
              <p className="whitespace-pre-wrap">{t.description}</p>
              <div className="summary">
                <small>Classification</small>
                {t.explanation}
              </div>
              <p>
                Requested by <b>{t.requester}</b> · {date(t.created_at)}
              </p>
              {t.device && (
                <>
                  <Device item={t.device} />
                  <small>{t.device.checks.join(" · ")}</small>
                </>
              )}
              {t.resolution && (
                <div className="rounded-lg p-4 bg-emerald-50">
                  Resolution · {t.resolution}
                </div>
              )}
              <ActivityTimeline entries={t.history} />{" "}
            </section>
            <section className="summary stack">
              <h2>Assignment</h2>
              <p>{t.agent || "Awaiting assignment"}</p>
              <div>
                <small>Service level</small>
                <Badge value={serviceLevel(t)} />{" "}
              </div>
              <Actions ticket={t} />
            </section>
          </div>
        )}
      </Result>
    </Panel>
  );
}
export const ticketColumns = (open) => [
  [
    "Ticket",
    null,
    (t) => (
      <button className="link" onClick={() => open(t.id)}>
        <small>{t.code}</small>
        {t.title}
      </button>
    ),
  ],
  ["Requester", "requester"],
  ["Priority", null, (t) => <Badge value={t.priority} />],
  ["Status", null, (t) => <Badge value={t.status} />],
  ["Assigned to", null, (t) => t.agent || "Unassigned"],
  ["Created", null, (t) => <small>{date(t.created_at)}</small>],
];
export default function Tickets() {
  const { me } = useDesk();
  const { state, params, set } = useList("/tickets");
  const [id, show] = useState(null),
    [, update] = useSearchParams();
  const employee = me.role === "EMPLOYEE";
  const hasFilters = ["q", "status", "priority", "queue", "active"].some((key) =>
    params.has(key),
  );
  const columns = ticketColumns(show).filter(
    ([key]) => !employee || key !== "Requester",
  );
  const choose = (key, all, options) => (
    <select
      aria-label={all}
      value={params.get(key) || ""}
      onChange={(e) => set(key, e.target.value)}
    >
      <option value="">{all}</option>
      {options.map((s) => (
        <option key={s} value={s}>
          {label(s)}
        </option>
      ))}
    </select>
  );
  return (
    <>
      <Heading
        title={
          employee
            ? "My tickets"
            : me.role === "ADMIN"
              ? "Ticket routing"
              : "My queue"
        }
        sub={
          employee
            ? "Follow your requests and add updates."
            : "Active tickets first, ordered by priority and then oldest first."
        }
      >
        <Button onClick={() => show(0)}>
          <Plus size={16} />
          {employee ? "Report a problem" : "New ticket"}
        </Button>
      </Heading>
      <section className="card">
        <Toolbar title="tickets" params={params} set={set}>
          {choose("status", "All statuses", [
            "OPEN",
            "ASSIGNED",
            "IN_PROGRESS",
            "RESOLVED",
            "CLOSED",
          ])}
          {!employee && (
            <select
              aria-label="Ticket queue"
              value={params.get("queue") || ""}
              onChange={(e) => set("queue", e.target.value)}
            >
              <option value="">All tickets</option>
              <option value="assigned">
                {me.role === "IT_SUPPORT" ? "Assigned to me" : "Assigned"}
              </option>
              <option value="unassigned">Unassigned</option>
              <option value="mine">My requests</option>
            </select>
          )}
          {choose("priority", "All priorities", priorities)}
        </Toolbar>
        <Result state={state}>
          {(d) => (
            <>
              <div className="result-bar">
                <p role="status">
                  {d.total} {d.total === 1 ? "ticket" : "tickets"} found
                </p>
                {hasFilters && <span className="badge">Filters applied</span>}
              </div>
              <div className="filters">
                <span>
                  {d.total} {d.total === 1 ? "ticket" : "tickets"}
                </span>
                {["q", "status", "priority", "queue", "active"]
                  .filter((key) => params.has(key))
                  .map((key) => (
                    <button
                      key={key}
                      onClick={() => set(key, "")}
                      aria-label={"Clear " + (key === "q" ? "search" : key)}
                    >
                      {key === "active"
                        ? "Active"
                        : key === "q"
                          ? params.get(key)
                          : label(params.get(key))}{" "}
                      ×
                    </button>
                  ))}
              </div>
              {d.items.length ? (
                <Table
                  filtered={hasFilters}
                  rows={d.items}
                  columns={columns}
                />
              ) : hasFilters ? (
                <Table filtered rows={[]} columns={columns} />
              ) : (
                <EmptyState
                  title={employee ? "No tickets yet" : "No tickets in this view"}
                  text={
                    employee
                      ? "Report a problem when your device needs support, or check back for new updates."
                      : "Clear a filter or create a new ticket to see more results."
                  }
                  action={
                    <Button onClick={() => show(0)}>
                      {employee ? "Report a problem" : "New ticket"}
                    </Button>
                  }
                  icon={Inbox}
                />
              )}
              <Pager data={d} set={set} />
            </>
          )}
        </Result>
      </section>
      {(id === 0 || params.has("new")) && (
        <Report
          asset={params.get("new")}
          close={() => {
            show(null);
            if (params.has("new")) {
              const next = new URLSearchParams(params);
              next.delete("new");
              update(next, { replace: true });
            }
          }}
        />
      )}
      {!!id && <TicketDetails id={id} close={() => show(null)} />}
    </>
  );
}

function ActivityTimeline({ entries }) {
  return (
    <div className="timeline stack">
      <h2>Timeline</h2>
      {entries.map((h, i) => (
        <div key={i} className="pl-4 border-l-2 border-[#e3d8cb] text-sm">
          <b>{h.event}</b>
          <small>
            {h.actor} · {date(h.time)}
          </small>
          <p className="mt-1">{h.message}</p>
        </div>
      ))}
    </div>
  );
}
