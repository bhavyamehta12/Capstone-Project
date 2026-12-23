import { useState } from "react";
import { useDesk } from "./hooks";
import { api } from "./api";
import { Button, Field, Form } from "./UI";
import { Picker } from "./Inventory";
export default function Actions({ ticket: t }) {
  const { me, refresh } = useDesk(),
    [mode, change] = useState(""),
    [initial, snapshot] = useState(t.version);
  const admin = me.role === "ADMIN",
    agent = me.role === "IT_SUPPORT" && me.id === t.assigned_to;
  function select(action) {
    snapshot(t.version);
    change(action);
  }
  const apply =
    (path, extra = {}) =>
    async (body) => {
      await api(
        "/tickets/" + t.id + (path ? "/" + path : ""),
        path ? "POST" : "PUT",
        { ...body, ...extra, version: t.version },
      );
      select("");
      refresh("Ticket updated");
    };
  if (t.status === "CLOSED") return null;
  if (mode && initial !== t.version)
    return (
      <div role="alert">
        This ticket changed. Review the latest update.
        <Button onClick={() => select("")}>Review</Button>
      </div>
    );
  const open = t.status !== "RESOLVED";
  return mode ? (
    <div className="stack">
      {mode === "route" && (
        <Form action="Assign ticket" submit={apply("assign")}>
          <Picker role="IT_SUPPORT" name="assigned_to" title="Agent" />
          {!!t.assigned_to && (
            <Field name="reason" title="Reason for reassignment" required />
          )}
        </Form>
      )}
      {mode === "priority" && (
        <Form action="Update priority" submit={apply("")}>
          <Field
            name="priority"
            title="Priority"
            defaultValue={t.priority}
            options={["LOW", "MEDIUM", "HIGH", "CRITICAL"]}
          />
          <Field name="reason" title="Reason for change" required />
        </Form>
      )}
      {mode === "comment" && (
        <Form action="Post comment" submit={apply("comments")}>
          <Field area name="message" title="Additional information" required />
        </Form>
      )}
      {mode === "resolve" && (
        <Form action="Confirm resolution" submit={apply("resolve")}>
          {[["resolution_summary","Resolution summary"],["problem_identified","Problem identified"],["work_performed","Work performed"],["solution_applied","Solution applied"]].map(([name,title])=><Field key={name} area name={name} title={title} required/>)}
        </Form>
      )}
      <Button variant="ghost" onClick={() => select("")}>
        Cancel
      </Button>
    </div>
  ) : (
    <div className="flex flex-wrap gap-2">
      {admin && open && (
        <>
          <Button onClick={() => select("route")}>
            {t.assigned_to ? "Reassign" : "Route ticket"}
          </Button>
          <Button variant="secondary" onClick={() => select("priority")}>
            Change priority
          </Button>
        </>
      )}
      {agent && t.status === "ASSIGNED" && (
        <Form
          key={t.version}
          action="Start work"
          submit={apply("", { status: "IN_PROGRESS" })}
        />
      )}
      {agent && t.status === "IN_PROGRESS" && (
        <Button onClick={() => select("resolve")}>Resolve ticket</Button>
      )}
      {(admin || t.created_by === me.id) && !open && (
        <Form
          action="Close ticket"
          confirmChange={() =>
            "Close " + t.code + " after reviewing its resolution?"
          }
          submit={apply("close")}
        >{admin && <Field title="Closure reason" name="reason" required/>}</Form>
      )}
      <Button variant="secondary" onClick={() => select("comment")}>
        Add comment
      </Button>
    </div>
  );
}
