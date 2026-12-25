import { Suspense, useEffect, useState, useCallback } from "react";
import {
  NavLink,
  Routes,
  Route,
  Link,
  useNavigate,
  useLocation,
} from "react-router-dom";
import * as Menu from "@radix-ui/react-dropdown-menu";
import { Home, Reports, ActivityLog } from "./Insights";
import { LayoutDashboard, ChartColumn, History } from "lucide-react";
import Tickets from "./Tickets";
import { Ticket } from "lucide-react";
import { useLive } from "./live";
import Inventory from "./Inventory";
import ForgotPassword from "./ForgotPassword";
import ResetPassword from "./ResetPassword";
import {
  Laptop,
  Users,
  Menu as Bars,
  LogOut,
  User,
  ChevronDown,
  X,
  PanelLeftClose,
  PanelLeftOpen,
} from "lucide-react";
import { api, sessionToken, label } from "./api";
import { Context } from "./hooks";
import { Login, Team, Brand, Profile } from "./Accounts";
import { Button } from "./UI";
export default function App() {
  const [me, setMe] = useState(),
    [revision, bump] = useState(0),
    [message, notify] = useState(""),
    [open, toggle] = useState(false),
    [failed, fail] = useState(false);
  useEffect(() => {
    const media = matchMedia("(min-width: 951px)");
    function resize() {
      if (media.matches) toggle(false);
    }
    media.addEventListener("change", resize);
    return () => media.removeEventListener("change", resize);
  }, []);
  function dismiss() {
    toggle(false);
    requestAnimationFrame(() =>
      document.querySelector(".top .mobile")?.focus(),
    );
  }
  const navigate = useNavigate(),
    location = useLocation();
  const signed = useCallback(
    (user) => {
      sessionToken(user?.csrf);
      setMe(user);
      if (!user) navigate("/");
    },
    [navigate],
  );
  const refresh = useCallback((msg) => {
    bump((x) => x + 1);
    if (msg) notify(msg);
  }, []);
  useEffect(() => {
    api("/auth/me")
      .then((user) => {
        sessionToken(user.csrf);
        setMe(user);
      })
      .catch((e) => (e.status === 401 ? setMe(null) : fail(true)));
  }, []);
  useEffect(() => {
    const expired = () => signed(null);
    window.addEventListener("expired", expired);
    return () => window.removeEventListener("expired", expired);
  }, [signed]);
  useEffect(() => {
    const t = setTimeout(() => notify(""), 4000);
    return () => clearTimeout(t);
  }, [message]);
  useEffect(() => {
    toggle(false);
  }, [location.pathname]);
  const live = useLive(me?.id, refresh);
  if (failed)
    return (
      <main className="p-12">
        Cannot connect to AssetDesk.{" "}
        <Button onClick={() => window.location.reload()}>Retry</Button>
      </main>
    );
  if (me === undefined)
    return (
      <p role="status" className="p-10">
        Opening workspace…
      </p>
    );
  if (location.pathname === "/forgot-password") return <ForgotPassword />;
  if (location.pathname === "/reset-password") return <ResetPassword />;
  if (!me) return <Login signed={signed} />;
  const admin = me.role === "ADMIN";
  const support = me.role === "IT_SUPPORT";
  const pages = [
    ...(support
      ? []
      : [
          [
            "/",
            admin ? "Overview" : "Home",
            LayoutDashboard,
            <Home key="home" />,
          ],
        ]),
    [
      support ? "/" : "/tickets",
      admin ? "Tickets" : support ? "My queue" : "My tickets",
      Ticket,
      <Tickets key="tickets" />,
    ],
    [
      "/assets",
      admin ? "Inventory" : support ? "Support equipment" : "My equipment",
      Laptop,
      <Inventory key="assets" />,
    ],
    ...(admin
      ? [
          ["/team", "Team", Users, <Team key="team" />],
          ["/reports", "Reports", ChartColumn, <Reports key="reports" />],
          [
            "/activity",
            "Activity log",
            History,
            <ActivityLog key="activity" />,
          ],
        ]
      : []),
  ];
  return (
    <Context.Provider value={{ me, signed, refresh, revision }}>
      <div
        className="shell"
        onKeyDown={(e) => {
          if (e.key === "Escape" && open) {
            dismiss();
          }
        }}
      >
        <AppSidebar open={open} dismiss={dismiss} pages={pages} me={me} />
        <div className="work" inert={open || undefined}>
          <AppHeader
            {...{
              open,
              toggle,
              pages,
              location,
              live,
              me,
              signed,
              notify,
            }}
          />
          <main className="content">
            <Suspense
              fallback={
                <div role="status" className="skeleton">
                  <span className="sr-only">Loading…</span>
                </div>
              }
            >
              <Routes>
                {pages.map(([path, , , view]) => (
                  <Route key={path} path={path} element={view} />
                ))}
                <Route path="/profile" element={<Profile />} />
                <Route
                  path="*"
                  element={
                    <section className="card stack p-6">
                      <h1>Page unavailable or access denied</h1>
                      <p>
                        Check the address or contact your administrator to
                        request access.
                      </p>
                      <Link className="link" to="/">
                        Return to workspace
                      </Link>
                    </section>
                  }
                />
              </Routes>
            </Suspense>
          </main>
        </div>
        {message && (
          <div className="toast" role="status">
            {message}
          </div>
        )}
      </div>
    </Context.Provider>
  );
}

function AppSidebar({ open, dismiss, pages, me }) {
  const [collapsed, setCollapsed] = useState(false);
  return (
    <>
      {open && (
        <button
          className="backdrop"
          aria-label="Dismiss menu"
          onClick={dismiss}
        />
      )}
      <aside className={[open ? "open" : "", collapsed ? "collapsed" : ""].filter(Boolean).join(" ")}>
        <Brand />
        <button
          className="sidebar-toggle"
          type="button"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          aria-pressed={collapsed}
          onClick={() => setCollapsed((value) => !value)}
        >
          {collapsed ? <PanelLeftOpen size={17} /> : <PanelLeftClose size={17} />}
        </button>
        <button
          className="mobile"
          onClick={dismiss}
          aria-label="Close navigation"
        >
          <X />
        </button>
        <small>Workspace</small>
        <nav>
          {pages.map(([path, title, Icon]) => (
            <NavLink
              key={path}
              to={path}
              title={title}
              aria-label={title}
              onClick={dismiss}
            >
              <Icon size={19} />
              <span>{title}</span>
            </NavLink>
          ))}
        </nav>
        <div className="sidefoot">
          IT service desk
          <br />
          <span>{label(me.role)} workspace</span>
        </div>
      </aside>
    </>
  );
}
function AppHeader({
  open,
  toggle,
  pages,
  location,
  live,
  me,
  signed,
  notify,
}) {
  return (
    <div className="top">
      <button
        className="mobile"
        aria-label="Open navigation"
        aria-expanded={open}
        onClick={() => {
          toggle(true);
          requestAnimationFrame(() =>
            document.querySelector("aside .mobile")?.focus(),
          );
        }}
      >
        <Bars />
      </button>
      <span className="crumb">
        AssetDesk &nbsp; / &nbsp;{" "}
        {pages.find((p) => p[0] === location.pathname)?.[1] ||
          (location.pathname === "/profile" ? "Profile" : "Page unavailable")}
      </span>
      <div className="ml-auto flex items-center gap-2 text-xs text-slate-600">
        <span
          className={
            "rounded-full w-2 h-2 " +
            (live === "Live" ? "bg-emerald-600" : "bg-amber-600")
          }
        />
        {live}
      </div>
      <Menu.Root>
        <Menu.Trigger className="profile">
          <span className="avatar">
            {me.name
              .split(" ")
              .map((x) => x[0])
              .slice(0, 2)
              .join("")}
          </span>
          <span>
            {me.name}
            <small>{label(me.role)}</small>
          </span>
          <ChevronDown size={15} />
        </Menu.Trigger>
        <Menu.Portal>
          <Menu.Content className="dropdown" align="end" sideOffset={8}>
            <Menu.Item asChild>
              <Link to="/profile">
                <User size={16} />
                Profile & security
              </Link>
            </Menu.Item>
            <Menu.Item
              onSelect={async () => {
                try {
                  await api("/auth/logout", "POST");
                  signed(null);
                } catch (e) {
                  if (e.status === 401) signed(null);
                  else notify(e.message);
                }
              }}
            >
              <LogOut size={16} />
              Sign out
            </Menu.Item>
          </Menu.Content>
        </Menu.Portal>
      </Menu.Root>
    </div>
  );
}
