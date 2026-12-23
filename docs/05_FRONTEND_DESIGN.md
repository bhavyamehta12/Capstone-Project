# AssetDesk · Frontend design

**Goal** · A support agent should see which case needs attention, why and what action is possible without leaving the queue. Employees should be able to report a problem directly from the device they recognize.

## Information architecture

Use React Router with nested layouts and role-aware entry redirects. Browser paths below belong to the SPA. REST calls use the API proxy. Keep links shareable within the viewer's permissions.

```text
/login  ·  /register
/                         restore identity and redirect by role
  /admin                  operations overview
    /employees            search, filters, create and edit
    /employees/:id        profile, custody and open work
    /assets               inventory and add asset
    /assets/:id           details, custody history, assign, transfer and return
    /tickets              all cases, unassigned work and routing
    /tickets/:id          timeline, priority, ownership and closure
    /sla                  approaching deadlines and breaches
    /reports              ticket, asset and SLA tabs with CSV download
    /activity             filtered audit trail
  /support                assigned queue ordered by urgency
    /tickets/:id          investigation, reporter assets, comments and resolution
  /employee               personal overview
    /assets               my assigned equipment
    /assets/:id           device details and report a problem
    /tickets              my tickets
    /tickets/new          report a problem
    /tickets/:id          status, timeline and additional information
/profile  ·  /settings    personal details, time zone and password
/forbidden  ·  *          access refused and missing page
```

Each indented route under a role inherits that role prefix. On session expiry clear sensitive data and return to login. Restore only validated local routes. Admin settings do not expose infrastructure secrets.

## Three landing experiences

| Role | Primary working surface | Live data and actions |
|---|---|---|
| Admin | Compact summary strip above an unassigned queue and an SLA risk list. A narrow inventory breakdown links to filtered inventory. | Dashboard aggregates and report drill-downs. Route a ticket from the queue, open an employee or transfer equipment. |
| Support | Dense deadline-ordered queue with status tabs, time left, priority, reporter and linked equipment. A desktop detail pane preserves list position. | Scoped tickets and reporter assets. Start work, add a comment or record resolution. Reassignment removes prior access. |
| Employee | Clear “Report a problem” action followed by assigned devices and recent case progress. | Own assets and tickets. Preselect a device, submit an issue, read the timeline or add information. |

On the admin SLA screen, show separate “Due soon” and “Breached” filters. A row opens the underlying case. On reports show the date range, included population, last refresh time, numerator and denominator for rates, with a tabular alternative for charts. Display a meaningful empty state when data is absent. Never invent trend lines or fill gaps with mock counts.

## Visual system

| Token | Proposed value and use |
|---|---|
| Navigation | Deep navy `#10213B`, current item `#203F68`, white label, slim blue selection marker and Lucide icon. Brand at top, profile and logout at bottom. |
| Workspace | Soft `#F5F7FA` canvas, `#FFFFFF` surfaces, `#DCE3EC` separators. Use hairlines on tables and restrained shadows on overlays. |
| Text and action | Ink `#142338`, secondary `#475569`, primary blue `#1D4ED8` with white text, hover `#1E40AF`. Strong visible focus ring with offset. |
| State | Green for resolved or available, amber for approaching deadlines, red for breaches or errors, blue for active work, slate for closed or retired. Pair every tone with text and a distinct icon where useful. |
| Typography | System sans with Segoe UI preference, 14/20 body and table text, 12/16 metadata, 24/32 page titles. Tabular numerals for countdowns and counts. |
| Rhythm | 4 px base, 8 px related items, 16 px internal padding, 24 px page gutters. 8 px corners and 44–48 px table rows. Keep the primary action near its heading. |
| Motion | 120–180 ms focus, disclosure and panel transitions. Respect reduced motion. Avoid decorative animation, glass effects and oversized cards. |

At 1200 px and wider use a 240 px sidebar and optional detail pane. At 768–1199 px collapse to an accessible icon rail and open detail as a page. Below 768 px use a labeled menu drawer, single column, compact row summaries and full-width forms. Preserve critical ID, state and SLA at 360 px. Keep full details reachable without page-wide horizontal scrolling.

## Reuse and interaction contracts

- Choose Vite's React JavaScript template. Use ES6+, JSX, Tailwind CSS, free shadcn/ui primitives, TanStack Table, React Router and Lucide React. Set `"tsx": false` in `components.json`. Components use `.jsx`. Hooks, API services, business rules and utilities use `.js`. Use ESLint and targeted JSDoc. No TypeScript application files.
- Share AppShell, RoleNav, PageHeader, StatusBadge, SlaClock, DataTable, FilterBar, FormField, ConfirmDialog, EmptyState, ErrorPanel, ConnectionBanner and Timeline. Keep feature-specific columns, validation and commands beside each page.
- DataTable controls server pagination, sortable columns, search and filters through URL parameters. Reset page on filter changes, cancel obsolete requests and preserve focus after updates. Each visible action maps to a permitted [API operation](04_API_DESIGN.md).
- Assignment shows current holder, target employee and transfer reason before confirmation. Resolution requires text. Comment forms preserve drafts on recoverable errors. Disable duplicate submits, announce success after the server confirms and explain stale data on 409.
- The shared session client attaches CSRF headers and handles expiry. One socket per tab refreshes affected resources, preserves an in-progress form and marks conflicts. Countdown uses server time with a local timer. Announce changes of urgency without reading every second aloud.
- Login uses a centered, narrow form with persistent labels, password reveal, keyboard submit and inline errors. Navigation supports keyboard traversal, skip links, dialog focus restoration and screen-reader labels for icon buttons. Include loading skeletons, true zero results, clear filters, retry and offline states.

## Reference decisions

Use the [dashboard](https://ui.shadcn.com/blocks/dashboard) for density, [sidebar](https://ui.shadcn.com/blocks/sidebar) for navigation behavior and [login](https://ui.shadcn.com/blocks/login) for form hierarchy. Adapt the [JavaScript configuration](https://ui.shadcn.com/docs/javascript) and [data table guidance](https://ui.shadcn.com/docs/components/radix/data-table) to original role-specific pages. Do not reproduce a showcase dashboard.
