# AssetDesk · Seven-minute demonstration

**Presenter script, pending live delivery.** Use fictional local data. Start DEV with `.\Start.cmd`. Before screen sharing sign in to Priya, Maya (admin) and Arjun (support) in three separate browser profiles. Keep credentials and logs out of the presentation. Prepare the [slide source](PRESENTATION.md) and test results in advance.

| Time | Action | Explain and verify |
|---|---|---|
| 0:00–0:40 | Show Priya's home and LAP-1023 | EMP-102 has a Dell Latitude 5440. Each view is populated from PostgreSQL. Sam does not see this laptop or Priya's cases. |
| 0:40–1:30 | In Inventory assign a spare available device to Sam. Reopen it and open Reassign. | Sam is excluded as the current owner. Return the spare to make the demonstration repeatable. Show the transaction test for simultaneous admins. Never transfer Priya's laptop during the demo. |
| 1:30–2:25 | On Priya's laptop choose Report a problem. Enter “My laptop is not starting” and “Blank screen after pressing power.” | Point out Hardware, HIGH and the boot rule before submitting. Copy the generated case code. All timestamps are live. |
| 2:25–3:00 | Explain the service level badge. | Compare active and resolved cases using the SLA report. |
| 3:00–4:10 | Admin searches the code, opens it, selects Route ticket and chooses Arjun. | The item enters his queue. Start work. Show the diagnostic checks, priority explanation and timeline. |
| 4:10–5:10 | Arjun clicks Resolve ticket and records “Replaced the failed adapter. Laptop boots normally.” | Watch Priya's open ticket change without reloading. Show the note and close as Priya. Resolution fixes the SLA outcome. |
| 5:10–6:00 | Find the case in Activity log, open the SLA report and filter today's creation date. | Explain why closed cases contribute once. Export the same cohort. |
| 6:00–7:00 | Review rollback, ownership and restart evidence. | A simulated audit failure leaves the ticket and history counts unchanged and publishes no notification. Explain the one-worker boundary and remaining review steps. |

## Rehearsal commands

From `AssetDesk_Reference` in a separate QA shell with QA initialized, use the following targeted tests. Tests run against the private QA profile.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_inventory.py::test_race tests/test_tickets.py::test_rollback tests/test_flow.py::test_complete
node frontend/tests/journey.js
```

If no equipment is available, use an authorized return of a fictional spare first. Keep the DEV app and the private QA test results clearly distinguished. A browser rehearsal and these notes do not establish that a live presentation has been delivered.
