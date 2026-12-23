import { useState } from "react";
import { useDesk, useData, useList } from "./hooks";
import { api, label } from "./api";
import {
  Button,
  Field,
  Form,
  Panel,
  Result,
  Pager,
  Table,
  Badge,
} from "./UI";
export default function AssetRequests({ admin }) {
  const [open, setOpen] = useState(false),
    [review, setReview] = useState(null);
  const { refresh } = useDesk(),
    { state, set } = useList("/asset-requests");
  const catalog = useData(open ? "/requestable-assets" : null);
  const columns = [
    ["Asset", "asset_tag"],
    ["Type", null, (r) => label(r.request_type)],
    ["Requested by", "employee"],
    ["Reason", "reason"],
    ["Status", null, (r) => <Badge value={r.status} />],
    ["Decision note", null, (r) => r.decision_note || "—"],
  ];
  return (
    <section className="card p-5 mb-5 stack">
      <div className="bar">
        <h2>{admin ? "Asset requests" : "My asset requests"}</h2>
        {!admin && (
          <Button onClick={() => setOpen(true)}>Request new asset</Button>
        )}
      </div>
      <Result state={state}>
        {(d) => (
          <>
            {!d.items.length ? (
              <p className="p-5 text-center text-slate-500">
                No requests yet.
              </p>
            ) : (
              <Table
                rows={d.items}
                columns={columns}
                rowActions={(r) =>
                  admin && r.status === "PENDING" ? (
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => setReview(r)}
                    >
                      Review
                    </Button>
                  ) : null
                }
              />
            )}
            <Pager data={d} set={set} />
          </>
        )}
      </Result>
      {open && (
        <Panel title="Request new asset" close={() => setOpen(false)}>
          <Result state={catalog}>
            {(items) =>
              items.length ? (
                <Form
                  action="Send request"
                  submit={async (body) => {
                    await api("/asset-requests", "POST", body);
                    setOpen(false);
                    refresh("Request sent to Admin");
                  }}
                >
                  <Field
                    required
                    title="Available equipment"
                    name="asset_id"
                    options={items.map((i) => ({
                      value: i.id,
                      label: i.label,
                    }))}
                  />
                  <Field required area title="Reason" name="reason" />
                </Form>
              ) : (
                <p>No equipment currently available to request.</p>
              )
            }
          </Result>
        </Panel>
      )}
      {review && (
        <Panel
          title={"Review " + review.asset_tag}
          close={() => setReview(null)}
        >
          <p>
            {review.employee} · {review.reason}
          </p>
          <Form
            action="Save decision"
            submit={async (body) => {
              await api(
                "/asset-requests/" + review.id + "/decision",
                "POST",
                body,
              );
              setReview(null);
              refresh("Decision recorded");
            }}
          >
            <Field
              title="Decision"
              name="decision"
              required
              options={[
                { value: "", label: "Choose a decision" },
                "APPROVED",
                "REJECTED",
              ]}
            />
            <Field
              required
              area
              title="Decision note"
              name="decision_note"
            />
          </Form>
        </Panel>
      )}
    </section>
  );
}
