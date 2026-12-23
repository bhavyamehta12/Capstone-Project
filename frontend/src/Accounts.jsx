import { useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Box, ArrowRight, Eye, EyeOff } from "lucide-react";
import { api, label } from "./api";
import { useDesk, useList, useData } from "./hooks";
import {
  Heading,
  Panel,
  Button,
  Form,
  Field,
  Result,
  Toolbar,
  Pager,
  Table,
  Badge,
} from "./UI";
export function Brand() {
  return (
    <div className="brand">
      <span>
        <Box size={24} />
      </span>
      <b>AssetDesk</b>
    </div>
  );
}
export function Login({ signed }) {
  const [join, toggle] = useState(false),
    [visible, show] = useState(false);
  return (
    <main className="login">
      <section className="brandSide">
        <Brand />
        <div className="hero">
          <h1>
            Equipment & support,
            <br />
            in one place.
          </h1>
          <p>
            Track your devices, report an issue and follow every step of the
            fix.
          </p>
          <img alt="" src="/workspace.svg" />
        </div>
        <small>AssetDesk &nbsp; / &nbsp; IT Operations</small>
      </section>
      <section className="auth">
        <div>
          <h1>{join ? "Create account" : "Welcome back"}</h1>
          <p>
            {join
              ? "Register as an employee."
              : "Sign in to your AssetDesk workspace."}
          </p>
          <Form
            key={String(join)}
            action={
              <>
                {join ? "Create account" : "Sign in"}
                <ArrowRight size={17} />
              </>
            }
            submit={async (data) => {
              if (join) await api("/auth/register", "POST", data);
              signed(
                await api("/auth/login", "POST", {
                  email: data.email,
                  password: data.password,
                }),
              );
            }}
          >
            {join && (
              <Field
                title="Full name"
                name="name"
                autoComplete="name"
                required
              />
            )}
            <Field
              title="Email address"
              type="email"
              name="email"
              required
              placeholder="you@company.com"
              autoComplete="username"
            />
            <div className="relative">
              <Field
                title={join ? "Password (10–128 characters)" : "Password"}
                maxLength={128}
                name="password"
                required
                type={visible ? "text" : "password"}
                minLength={join ? 10 : 1}
                placeholder={
                  join ? "At least 10 characters" : "Enter your password"
                }
                autoComplete={join ? "new-password" : "current-password"}
              />
              <button
                className="absolute right-3 bottom-3"
                type="button"
                aria-label={visible ? "Hide password" : "Show password"}
                onClick={() => show(!visible)}
              >
                {visible ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </Form>
          <div className="text-sm text-center mt-7">
            {join ? "Already registered?" : "New employee?"}{" "}
            <button className="link" onClick={() => toggle(!join)}>
              {join ? "Sign in" : "Create account"}
            </button>
          </div>
        </div>
      </section>
    </main>
  );
}
export function Team() {
  const { state, params, set } = useList("/users"),
    [user, edit] = useState(null),
    { refresh } = useDesk();
  return (
    <>
      <Heading title="Team" sub="Manage accounts and access.">
        <Button onClick={() => edit({})}>
          <Plus size={16} />
          Add user
        </Button>
      </Heading>
      <section className="card">
        <Toolbar title="team" params={params} set={set}>
          <select
            aria-label="Filter role"
            value={params.get("role") || ""}
            onChange={(e) => set("role", e.target.value)}
          >
            <option value="">All roles</option>
            {["ADMIN", "IT_SUPPORT", "EMPLOYEE"].map((v) => (
              <option key={v} value={v}>
                {label(v)}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter access"
            value={params.get("active") || ""}
            onChange={(e) => set("active", e.target.value)}
          >
            <option value="">All accounts</option>
            <option value="true">Active</option>
            <option value="false">Inactive</option>
          </select>
        </Toolbar>
        <Result state={state}>
          {(d) => (
            <>
              <Table
                rows={d.items}
                filtered={!!params.size}
                columns={[
                  [
                    "Name",
                    null,
                    (u) => (
                      <button className="link" onClick={() => edit(u)}>
                        {u.name}
                      </button>
                    ),
                  ],
                  ["ID", "code"],
                  ["Email", "email"],
                  ["Role", null, (u) => label(u.role)],
                  [
                    "Status",
                    null,
                    (u) => <Badge value={u.active ? "ACTIVE" : "INACTIVE"} />,
                  ],
                ]}
              />
              <Pager data={d} set={set} />
            </>
          )}
        </Result>
      </section>
      {user && (
        <Panel
          title={user.id ? "Edit user" : "Add user"}
          close={() => edit(null)}
        >
          <Form
            action="Save user"
            submit={async (data) => {
              if (user.id) {
                data.active = data.active === "true";
                data.version = user.version;
              }
              await api(
                user.id ? "/users/" + user.id : "/users",
                user.id ? "PUT" : "POST",
                data,
              );
              edit(null);
              refresh("User saved");
            }}
          >
            {user.id && <Equipment user={user} />}
            <Field
              title="Full name"
              name="name"
              defaultValue={user.name}
              required
            />
            {!user.id ? (
              <>
                <Field title="Email" type="email" name="email" required />
                <Field
                  title="Initial password (10–128 characters)"
                  maxLength={128}
                  type="password"
                  name="password"
                  minLength={10}
                  autoComplete="new-password"
                  required
                />
              </>
            ) : (
              <Field
                title="Account status"
                name="active"
                options={[
                  { value: "true", label: "Active" },
                  { value: "false", label: "Deactivate" },
                ]}
                defaultValue={String(user.active)}
              />
            )}
            <Field
              title="Role"
              name="role"
              defaultValue={user.role}
              options={["EMPLOYEE", "IT_SUPPORT", "ADMIN"]}
            />
          </Form>
        </Panel>
      )}
    </>
  );
}
function Equipment({ user }) {
  const state = useData("/assets?holder_id=" + user.id + "&size=12");
  const columns = [
    ["Tag", "tag"],
    ["Type", null, (a) => a.kind],
    ["Brand", "brand"],
    ["Model", "model"],
    ["Serial", "serial"],
    ["Status", null, (a) => <Badge value={a.status} />],
  ];
  return (
    <Result state={state}>
      {(d) => (
        <section className="summary">
          <h2>Assigned equipment · {d.total}</h2>
          {d.items.length ? (
            <Table rows={d.items} columns={columns} />
          ) : (
            <p className="text-slate-500">No equipment assigned.</p>
          )}
          {!!d.total && (
            <Link className="link mt-4 inline-block" to={"/assets?holder_id=" + user.id}>
              See in inventory
            </Link>
          )}
        </section>
      )}
    </Result>
  );
}
export function Profile() {
  const { me, signed, refresh } = useDesk();
  return (
    <>
      <Heading title="Your profile" sub={me.email + " · " + me.code} />
      <div className="card p-6 max-w-xl">
        <Form
          action="Save changes"
          submit={async (body) => {
            const data = await api("/auth/me", "PATCH", {
              ...body,
              version: me.version,
            });
            signed({ ...me, ...data });
            refresh("Profile saved");
          }}
        >
          <Field
            title="Display name"
            defaultValue={me.name}
            name="name"
            required
          />
        </Form>
        <h2 className="mt-8 mb-4">Security</h2>
        <Form
          action="Change password and sign out"
          submit={async (data) => {
            await api("/auth/password", "POST", data);
            signed(null);
          }}
        >
          <Field
            title="Current password"
            name="current_password"
            autoComplete="current-password"
            type="password"
            required
          />
          <Field
            title="New password (10–128 characters)"
            autoComplete="new-password"
            maxLength={128}
            type="password"
            name="password"
            minLength={10}
            required
          />
        </Form>
      </div>
      <Link className="link" to="/">
        Back to workspace
      </Link>
    </>
  );
}
