import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { api } from "./api";
import { Field, Form } from "./UI";

export default function ResetPassword() {
  const location = useLocation();
  const token = new URLSearchParams(location.hash.slice(1)).get("token") ||
    new URLSearchParams(location.search).get("token");
  const [done, setDone] = useState(false);
  return <main className="auth min-h-screen"><div>
    <h1>Reset your password</h1>
    {done ? <p role="status">Password updated. Sign in again with your new password.</p> :
      !token ? <p role="alert">Open the reset link from your email.</p> :
      <Form action="Save new password" submit={async data => {
        if (data.password !== data.confirm_password) throw new Error("Passwords must match");
        await api("/auth/reset-password", "POST", { ...data, token });
        setDone(true);
      }}>
        <Field title="New password (10 to 128 characters)" name="password" type="password" autoComplete="new-password" minLength={10} maxLength={128} required />
        <Field title="Confirm new password" name="confirm_password" type="password" autoComplete="new-password" required />
      </Form>}
    {!done && <Link className="link block mt-4" to="/forgot-password">Request another link</Link>}
    <Link className="link inline-block mt-4" reloadDocument to="/">Back to sign in</Link>
  </div></main>;
}
