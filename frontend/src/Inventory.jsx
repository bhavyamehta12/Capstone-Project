import AssetRequests from "./AssetRequests";
import { Link } from "react-router-dom";
import { useState } from "react";
import { Plus, Laptop, Monitor, Printer, Keyboard, Mouse } from "lucide-react";
import { api, label, date } from "./api";
import { useDesk, useData, useList } from "./hooks";
import {
  Button,
  Form,
  Field,
  Heading,
  Toolbar,
  Table,
  Pager,
  Result,
  Panel,
  Badge,
  EmptyState,
} from "./UI";
const types = { Laptop, Monitor, Printer, Keyboard, Mouse };
export function Device({ item, compact = false }) {
  const Icon = types[item.kind] || Laptop;
  return (
    <span className="flex gap-3 items-center">
      <span className="tile">
        <Icon size={20} />
      </span>
      <span>
        {item.brand} {item.model}
        <small>{item.tag}</small>
        {!compact && <small>{item.kind} | Serial: {item.serial || "Not recorded"}</small>}
      </span>
    </span>
  );
}
export function Picker({ role, name, title, exclude }) {
  const [q, search] = useState("");
  const state = useData(
    "/users?active=true&role=" + (role || "") + "&q=" + encodeURIComponent(q),
  );
  return (
    <>
      <Field
        title={"Find " + title.toLowerCase()}
        type="search"
        value={q}
        onChange={(e) => search(e.target.value)}
        placeholder="Name or staff ID"
      />
      <Result state={state}>
        {(d) => (
          <Field
            required
            title={title}
            name={name}
            options={[
              { value: "", label: "Select " + title.toLowerCase() },
              ...d.items
                .filter((u) => u.id !== exclude)
                .map((u) => ({
                  value: u.id,
                  label: u.name + " · " + u.code,
                })),
            ]}
          />
        )}
      </Result>
    </>
  );
}
function Related({ id }) {
  const { me } = useDesk();
  const state = useData("/tickets?asset_id=" + id + "&size=5&recent=true");
  return (
    <Result state={state}>
      {(d) => (
        <div className="stack">
          <h2>Related tickets · {d.total}</h2>
          {d.items.map((t) => (
            <Link
              key={t.id}
              className="link"
              to={(me.role === "IT_SUPPORT" ? "/" : "/tickets") + "?q=" + t.code}
            >
              {t.code} · {t.title}
            </Link>
          ))}
          {!d.total && <p>No linked tickets.</p>}
        </div>
      )}
    </Result>
  );
}
function Details({ id, close, admin }) {
  const state = useData(id ? "/assets/" + id : null);
  const [mode, choose] = useState("");
  const [snapshot, freeze] = useState(null);
  const set = (next) => {
    freeze(state.data);
    choose(next);
  };
  const { refresh } = useDesk();
  const item = snapshot || state.data || {};
  if (snapshot && state.data && snapshot.version !== state.data.version)
    return (
      <Panel title="Equipment changed" close={close}>
        <p role="alert">
          This device changed while you were editing. Review the latest owner or
          choose another device.
        </p>
        <Button
          onClick={() => {
            freeze(null);
            choose("");
          }}
        >
          Review current device
        </Button>
      </Panel>
    );
  const save = async (body) => {
    if ((mode === "assign" && item.holder) || mode === "return")
      body.assignment_id = item.assignment_id;
    if (id) body.version = item.version;

    await api(
      !id ? "/assets" : "/assets/" + id + (mode === "edit" ? "" : "/" + (mode === "assign" && item.holder ? "transfer" : mode)),
      mode === "edit" ? "PUT" : "POST",
      body,
    );
    close();
    refresh("Inventory updated");
  };
  const available = ["AVAILABLE", "UNDER_REPAIR", "LOST", "RETIRED"];
  return (
    <Panel
      wide={!!id && mode !== "edit"}
      title={id ? "Equipment details" : "Add asset"}
      close={close}
    >
      {!id || mode === "edit" ? (
        <Form
          action="Save asset"
          submit={save}
          confirmChange={(body) =>
            body.status === "RETIRED" && "Permanently retire " + item.tag + "?"
          }
        >
          {!id && (
            <>
              <Field title="Asset tag" name="tag" required />
              <Field
                title="Type"
                name="kind"
                options={Object.keys(types).map((x) => ({
                  value: x,
                  label: x,
                }))}
              />
              <Field title="Serial number" name="serial" required />
              <Field
                title="Purchase date"
                type="date"
                name="purchased"
                required
              />
            </>
          )}
          <Field
            title="Brand"
            name="brand"
            defaultValue={item.brand}
            required
          />
          <Field
            title="Model"
            name="model"
            defaultValue={item.model}
            required
          />
          {!!id && (
            <Field
              title="Condition"
              name="status"
              defaultValue={item.status}
              options={item.holder ? ["ASSIGNED"] : available}
            />
          )}
        </Form>
      ) : (
        <Result state={state}>
          {(a) => (
            <div className="split">
              <div className="stack">
                <Device item={a} />
                <p>
                  {a.kind} · Serial {a.serial} · Purchased {a.purchased}
                </p>
                <div className="detail-section">
                  <div className="detail-section-head">
                    <h2>Quick checks</h2>
                    <span className="badge">Asset details</span>
                  </div>
                  <ul className="list-disc pl-5">
                    {a.checks.map((c) => (
                      <li key={c}>{c}</li>
                    ))}
                  </ul>
                </div>
                <Related id={a.id} />
              </div>
              <div className="stack summary">
                <h2>Current assignment</h2>
                <div>
                  <Badge value={a.status} /> {a.holder}
                </div>
                {admin && a.status !== "RETIRED" && !mode && (
                  <div className="flex flex-wrap gap-2">
                    {["AVAILABLE", "ASSIGNED"].includes(a.status) && (
                      <Button onClick={() => set("assign")}>
                        {a.holder ? "Reassign" : "Assign"}
                      </Button>
                    )}
                    {a.holder && (
                      <Button variant="secondary" onClick={() => set("return")}>
                        Return
                      </Button>
                    )}
                    <Button variant="secondary" onClick={() => set("edit")}>
                      Edit or repair
                    </Button>
                  </div>
                )}
                {mode === "assign" && (
                  <Form
                    submit={save}
                    action="Confirm assignment"
                    confirmChange={(_, form) =>
                      "Assign " +
                      a.tag +
                      (a.holder ? " from " + a.holder : "") +
                      " to " +
                      form.elements.employee_id.selectedOptions[0].text +
                      "?"
                    }
                  >
                    {a.holder && <Field title="Transfer reason" name="reason" required/>}
                    <Picker

                      exclude={a.holder_id}
                      name="employee_id"
                      title="Account holder"
                    />
                  </Form>
                )}
                {mode === "return" && (
                  <Form
                    submit={save}
                    action="Record return"
                    confirmChange={(body) =>
                      "Return " +
                      a.tag +
                      " from " +
                      a.holder +
                      " as " +
                      label(body.status) +
                      "?"
                    }
                  >
                    <Field
                      name="status"
                      title="Return condition"
                      options={["AVAILABLE", "UNDER_REPAIR", "LOST"]}
                    />
                  </Form>
                )}
                {mode && (
                  <Button
                    variant="ghost"
                    onClick={() => {
                      freeze(null);
                      choose("");
                    }}
                  >
                    Back to details
                  </Button>
                )}
                {admin && (
                  <>
                    <h2>Custody history</h2>
                    {a.history.length ? (
                      <div className="custody">
                        {a.history.map((h) => (
                          <div key={h.start}>
                            <b>{h.employee}</b>
                            <small>
                              {date(h.start)} → {h.end ? date(h.end) : "Present"}
                            </small>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="muted">No previous assignments.</p>
                    )}
                  </>
                )}
              </div>
            </div>
          )}
        </Result>
      )}
    </Panel>
  );
}
export default function Inventory() {
  const { state, params, set } = useList("/assets");
  const [id, show] = useState(null);
  const { me } = useDesk(),
    admin = me.role === "ADMIN";
  const hasFilters = ["q", "kind", "status", "holder_id"].some((key) =>
    params.has(key),
  );
  return (
    <>
      <Heading
        title={
          admin
            ? "Inventory"
            : me.role === "IT_SUPPORT"
              ? "Support equipment"
              : "My equipment"
        }
        sub={
          admin
            ? "Track equipment, condition and ownership."
            : me.role === "IT_SUPPORT"
              ? "Your assigned equipment and equipment of requesters on your active cases."
              : "Devices currently assigned to you."
        }
      >
        {admin && (
          <Button onClick={() => show(0)}>
            <Plus size={17} />
            Add asset
          </Button>
        )}
      </Heading>
      <AssetRequests admin={admin}/>
      <section className="card">
        <Toolbar params={params} set={set} title="equipment">
          {me.role !== "EMPLOYEE" && <select aria-label="Equipment visibility" value={params.get("holder_id") || ""} onChange={e=>set("holder_id", e.target.value)}>
            <option value="">All visible equipment</option>
            <option value={me.id}>My assigned equipment</option>
            {params.get("holder_id") && params.get("holder_id") !== String(me.id) && <option value={params.get("holder_id")}>Selected account</option>}
          </select>}
          <select
            aria-label="Equipment type"
            value={params.get("kind") || ""}
            onChange={(e) => set("kind", e.target.value)}
          >
            <option value="">All types</option>
            {Object.keys(types).map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
          <select
            className="mobileSort"
            aria-label="Sort equipment"
            value={params.get("sort") || "tag"}
            onChange={(e) => set("sort", e.target.value)}
          >
            {["tag", "kind", "serial", "status"].flatMap((k) =>
              [k, "-" + k].map((v) => (
                <option key={v} value={v}>
                  {label(k)} {v === k ? "↑" : "↓"}
                </option>
              )),
            )}
          </select>
          <select
            aria-label="Condition"
            value={params.get("status") || ""}
            onChange={(e) => set("status", e.target.value)}
          >
            <option value="">All conditions</option>
            {["AVAILABLE", "ASSIGNED", "UNDER_REPAIR", "RETIRED", "LOST"].map(
              (s) => (
                <option key={s} value={s}>
                  {label(s)}
                </option>
              ),
            )}
          </select>
        </Toolbar>
        <Result state={state}>
          {(d) => (
            <>
              <div className="inventory-bar">
                <p role="status">
                  Showing <strong>{d.items.length}</strong> of{" "}
                  <strong>{d.total}</strong> matching assets
                </p>
                <div className="table-legend" aria-label="Status legend">
                  <span><i className="dot dot-available" />Available</span>
                  <span><i className="dot dot-assigned" />Assigned</span>
                  <span><i className="dot dot-repair" />Repair</span>
                  <span><i className="dot dot-risk" />Risk</span>
                </div>
              </div>
              {d.items.length ? (
                <Table
                  sort={(key) =>
                    set(
                      "sort",
                      (params.get("sort") || "tag") === key ? "-" + key : key,
                    )
                  }
                  rows={d.items}
                  filtered={hasFilters}
                  columns={[
                    [
                      "Device",
                      "tag",
                      (a) => (
                        <button className="link" onClick={() => show(a.id)}>
                          <Device item={a} compact />
                        </button>
                      ),
                    ],
                    ["Type", "kind"],
                    ["Serial", "serial", a => a.serial || "Not recorded"],
                    ["Status", "status", (a) => <Badge value={a.status} />],
                    ...(admin
                      ? [["Assigned to", null, (a) => a.holder || "—"]]
                      : me.role === "EMPLOYEE"
                        ? [
                            [
                              "Action",
                              null,
                              (a) => (
                                <Link
                                  className="link"
                                  to={"/tickets?new=" + a.id}
                                >
                                  Report a problem
                                </Link>
                              ),
                            ],
                          ]
                        : []),
                  ]}
                />
              ) : (
                <EmptyState
                  title={hasFilters ? "No equipment matches" : "No equipment yet"}
                  text={
                    hasFilters
                      ? "Try a different tag, type or condition, or clear the active filters."
                      : "Add an asset or adjust the visibility filter to see the inventory."
                  }
                  action={
                    <Button
                      variant="secondary"
                      onClick={() => set(null)}
                    >
                      Clear filters
                    </Button>
                  }
                  icon={Laptop}
                />
              )}
              <Pager data={d} set={set} />
            </>
          )}
        </Result>
      </section>
      {id !== null && (
        <Details id={id} close={() => show(null)} admin={admin} />
      )}
    </>
  );
}
