import { lazy, useState } from "react";
import { Link } from "react-router-dom";
import {
  Layers,
  Inbox,
  MonitorCheck,
  Wrench,
  Download,
  Plus,
  Ticket,
  ArrowRight,
  AlertTriangle,
} from "lucide-react";
import { useDesk, useData, useList } from "./hooks";
import { api, label, date } from "./api";
import {
  Button,
  Form,
  Heading,
  Panel,
  Result,
  Toolbar,
  Field,
  Table,
  Pager,
  Stat,
  EmptyState,
} from "./UI";
import { Device } from "./Inventory";
import { TicketDetails, ticketColumns } from "./Tickets";

const loadCharts = () => import("./features/reports/Charts");
const Volume = lazy(() => loadCharts().then((m) => ({ default: m.Volume })));
const Breakdown = lazy(() =>
  loadCharts().then((m) => ({ default: m.Breakdown })),
);

function MetricCard({ name, value, icon: Icon, tone = "", to, hint }) {
  return <Stat label={name} value={value} hint={hint} icon={Icon} tone={tone} to={to} />;
}

function Dashboard({ t, a }) {
  const active = t.total - t.resolved;
  return (
    <>
      <div className="metrics">
        <MetricCard
          name="Total assets"
          value={a.total}
          icon={Layers}
          to="/assets"
          hint="Everything in inventory"
        />
        <MetricCard
          name="Assigned assets"
          value={a.status.ASSIGNED || 0}
          icon={MonitorCheck}
          tone="green"
          to="/assets?status=ASSIGNED"
          hint="Currently with users"
        />
        <MetricCard
          name="Active tickets"
          value={active}
          icon={Ticket}
          tone="amber"
          to="/tickets?active=true"
          hint="Open and in progress"
        />
        <MetricCard
          name="Unassigned"
          value={t.status.OPEN || 0}
          icon={Inbox}
          tone="red"
          to="/tickets?status=OPEN"
          hint="Awaiting a route"
        />
      </div>
      <div className="quick quick-grid">
        <Link to="/assets?status=AVAILABLE">
          <MonitorCheck size={16} />
          <span>Available</span> <b>{a.status.AVAILABLE || 0}</b>
        </Link>
        <Link to="/assets?status=UNDER_REPAIR">
          <Wrench size={16} />
          <span>In repair</span> <b>{a.status.UNDER_REPAIR || 0}</b>
        </Link>
        <Link to="/reports?kind=sla">
          <AlertTriangle size={16} />
          <span>SLA breaches</span> <b>{t.breached}</b>
        </Link>
        <Link to="/tickets?status=OPEN">
          <Inbox size={16} />
          <span>New requests</span> <b>{t.status.OPEN || 0}</b>
        </Link>
      </div>
      <div className="analytics">
        <Volume values={t.volume} />
        <Breakdown title="Asset allocation" values={a.status} />
      </div>
    </>
  );
}

function RecentActivity() {
  const state = useData("/activity-logs?records=true&size=5");
  return (
    <section className="card mt-5">
      <div className="bar p-5">
        <h2>Recent activity</h2>
        <Link className="link" to="/activity">
          Activity history
        </Link>
      </div>
      <Result state={state}>
        {(d) =>
          d.items.length ? (
            d.items.map((a) => (
              <div className="event" key={a.request}>
                <b>{a.entity}</b>
                <span>
                  {label(a.action)} · {a.actor}
                </span>
                <small>{date(a.time)}</small>
              </div>
            ))
          ) : (
            <EmptyState
              title="No activity yet"
              text="Changes to accounts, equipment and tickets will appear here."
            />
          )
        }
      </Result>
    </section>
  );
}

export function Home() {
  const { me, refresh } = useDesk(),
    admin = me.role === "ADMIN";
  const [adding, setAdding] = useState(false);
  const assets = useData(admin ? null : "/assets?size=4"),
    tickets = useData(
      admin ? "/tickets?active=true&size=6" : "/tickets?recent=true&size=5",
    );
  const totals = useData(admin ? "/reports/tickets" : null),
    inventory = useData(admin ? "/reports/assets" : null);
  const [id, show] = useState(null);
  return (
    <>
      <Heading
        eyebrow={admin ? "Operations" : "Workspace"}
        title={admin ? "Operations overview" : "My workspace"}
        sub={
          admin
            ? "Inventory, requests and service performance."
            : "Your equipment and support requests in one place."
        }
      >
        <Button asChild>
          <Link to="/tickets?new=">
            {admin ? (
              <>
                <Inbox size={16} />
                New ticket
              </>
            ) : (
              <>
                <Plus size={16} />
                Report a problem
              </>
            )}
          </Link>
        </Button>
        {admin && (
          <Button onClick={() => setAdding(true)}>
            <Plus size={16} />
            Add user
          </Button>
        )}
      </Heading>
      {!admin && (
        <dl className="employee-metrics">
          {[
            [assets, "My devices"],
            [tickets, "Total tickets"],
          ].map(([state, name]) => (
            <div key={name} className="card">
              <dt>{name}</dt>
              <dd>
                <Result state={state}>{(data) => data.total}</Result>
              </dd>
            </div>
          ))}
        </dl>
      )}
      <div className={admin ? undefined : "employee-workspace"}>
        {admin ? (
          <Result state={totals}>
            {(t) => (
              <Result state={inventory}>
                {(a) => <Dashboard t={t} a={a} />}
              </Result>
            )}
          </Result>
        ) : (
          <section className="mb-8">
            <div className="bar">
              <h2>My equipment</h2>
              <Link className="link" to="/assets">
                View all
              </Link>
            </div>
            <Result state={assets}>
              {(d) =>
                d.total ? (
                  <div className="gear">
                    {d.items.map((a) => (
                      <div key={a.id} className="card p-5">
                        <Device item={a} compact />
                        <div className="mt-5">
                          <Link
                            className="link text-sm inline-flex items-center gap-2"
                            to={"/tickets?new=" + a.id}
                          >
                            Report a problem
                            <ArrowRight size={15} />
                          </Link>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <EmptyState
                    title="No equipment assigned"
                    text="Once a device is assigned to you, it will appear here."
                    action={
                      <Link className="link" to="/assets">
                        View inventory
                      </Link>
                    }
                  />
                )
              }
            </Result>
          </section>
        )}
        <section className="card">
          <div className="bar p-5">
            <h2>{admin ? "Priority queue" : "Recent tickets"}</h2>
            <Link
              className="link text-sm"
              to={admin ? "/tickets?active=true" : "/tickets"}
            >
              View all
            </Link>
          </div>
          <Result state={tickets}>
            {(d) => (
              <Table
                columns={ticketColumns(show).filter(
                  (_, i) => i !== (admin ? 4 : 1),
                )}
                rows={d.items}
              />
            )}
          </Result>
        </section>
      </div>
      {admin && <RecentActivity />}
      {!!id && <TicketDetails id={id} close={() => show(null)} />}
      {adding && (
        <Panel title="Add user" close={() => setAdding(false)}>
          <Form
            action="Create user"
            submit={async (data) => {
              await api("/users", "POST", {
                name: data.name,
                email: data.email,
                password: data.password,
                role: data.role,
                department: data.department || "General",
                job_title: data.job_title || "Staff",
              });
              setAdding(false);
              refresh("User created");
            }}
          >
            <Field title="Full name" name="name" required />
            <Field title="Email address" type="email" name="email" required />
            <Field
              title="Initial password"
              type="password"
              name="password"
              minLength={10}
              required
              hint="10 to 128 characters."
            />
            <Field
              title="Role"
              name="role"
              options={["EMPLOYEE", "IT_SUPPORT", "ADMIN"].map((v) => ({
                value: v,
                label: label(v),
              }))}
              defaultValue="EMPLOYEE"
              required
            />
            <Field title="Department" name="department" defaultValue="General" />
            <Field title="Job title" name="job_title" defaultValue="Staff" />
          </Form>
        </Panel>
      )}
    </>
  );
}

export function Reports() {
  const [kind, choose] = useState(
      new URLSearchParams(location.search).get("kind") === "sla"
        ? "sla"
        : "tickets",
    ),
    [start, from] = useState(""),
    [end, to] = useState("");
  const params = new URLSearchParams();
  if (start) params.set("start", start);
  if (end) params.set("end", end);
  const path = "/reports/" + kind + "?" + params;
  const state = useData(path);
  return (
    <>
      <Heading
        eyebrow="Analytics"
        title="Reports"
        sub={
          kind === "assets"
            ? "Filter by purchase date. Status reflects current inventory."
            : "Filter by creation date, inclusive · IST"
        }
      >
        {state.data && (
          <Button asChild>
            <a href={"/api" + path + "&format=csv"} download>
              <Download size={16} />
              Export CSV
            </a>
          </Button>
        )}
      </Heading>
      <div className="card toolbar mb-5">
        <Field
          title="Report"
          value={kind}
          onChange={(e) => choose(e.target.value)}
          options={["tickets", "assets", "sla"].map((v) => ({
            value: v,
            label: v === "sla" ? "SLA" : label(v),
          }))}
        />
        <Field
          title="From"
          type="date"
          value={start}
          onChange={(e) => from(e.target.value)}
        />
        <Field
          title="Through"
          type="date"
          value={end}
          onChange={(e) => to(e.target.value)}
        />
        <Button variant="ghost" onClick={() => { to(""); from(""); }}>
          Reset dates
        </Button>
      </div>
      <Result state={state}>
        {(d) => (
          <>
            <div className="metrics">
              <MetricCard name="Total" icon={Layers} value={d.total} />
              {kind === "assets" ? (
                <>
                  <MetricCard
                    name="Assigned"
                    icon={MonitorCheck}
                    value={d.status.ASSIGNED || 0}
                  />
                  <MetricCard
                    name="Available"
                    icon={Inbox}
                    tone="green"
                    value={d.status.AVAILABLE || 0}
                  />
                  <MetricCard
                    name="In repair"
                    icon={Wrench}
                    tone="amber"
                    value={d.status.UNDER_REPAIR || 0}
                  />
                </>
              ) : (
                <>
                  <MetricCard
                    name={kind === "sla" ? "Breached" : "Active"}
                    icon={Inbox}
                    tone="amber"
                    value={kind === "sla" ? d.breached : d.total - d.resolved}
                  />
                  <MetricCard
                    name="Resolved"
                    icon={MonitorCheck}
                    tone="green"
                    value={d.resolved}
                  />
                  <MetricCard
                    name="Average resolution"
                    icon={Ticket}
                    value={
                      d.average_seconds == null
                        ? "—"
                        : Math.round(d.average_seconds / 60) + " min"
                    }
                  />
                </>
              )}
            </div>
            {kind === "assets" ? (
              <div className="gear">
                <Breakdown title="Asset allocation" values={d.status} />
                <Breakdown title="Equipment type" values={d.types} />
              </div>
            ) : kind === "tickets" ? (
              <>
                <div className="analytics">
                  <Volume values={d.volume} />
                  <Breakdown title="Categories" values={d.category} />
                </div>
                <div className="gear">
                  <Breakdown title="Priority" values={d.priority} />
                  <Breakdown title="Ticket status" values={d.status} />
                </div>
              </>
            ) : (
              <>
                <p className="mb-4">
                  Compliance covers resolved tickets. Open breaches are tracked
                  separately. Average resolution includes closed tickets.
                </p>
                <div className="gear">
                  <Breakdown
                    title="SLA compliance"
                    values={{
                      MET: d.resolved - d.breached + d.overdue,
                      BREACHED: d.breached - d.overdue,
                    }}
                  />
                  <Breakdown
                    title="Active requests"
                    values={{
                      WITHIN_TARGET: d.total - d.resolved - d.overdue,
                      BREACHED: d.overdue,
                    }}
                  />
                </div>
              </>
            )}
          </>
        )}
      </Result>
    </>
  );
}

const actionLabels = { user_login: "Sign In", user_logout: "Sign out" };

export function ActivityLog() {
  const { params, state, set } = useList("/activity-logs");
  const hasFilters = ["q"].some((key) => params.has(key));
  return (
    <>
      <Heading
        eyebrow="Audit"
        title="Activity log"
        sub="Recorded account, equipment and ticket changes."
      />
      <div className="card">
        <Toolbar title="actor, event or reference" params={params} set={set} />
        <Result state={state}>
          {(d) => (
            <>
              <Table
                rows={d.items}
                filtered={hasFilters}
                columns={[
                  ["When", null, (a) => date(a.time)],
                  ["Actor", "actor"],
                  ["Event", null, (a) => actionLabels[a.action] || label(a.action)],
                  ["Reference", "entity"],
                  ["Request", null, (a) => a.request.slice(0, 10)],
                ]}
              />
              <Pager data={d} set={set} />
            </>
          )}
        </Result>
      </div>
    </>
  );
}