import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "./api";
import { Field, Form } from "./UI";

export default function ForgotPassword() {
  const [message, setMessage] = useState("");
  return <main className="auth min-h-screen"><div>
    <h1>Forgot password?</h1>
    {message ? <p role="status">{message}</p> : <>
      <p>Enter your work email to request a reset link.</p>
      <Form action="Send reset link" submit={async data => {
        const result = await api("/auth/forgot-password", "POST", data);
        setMessage(result.message);
      }}>
        <Field title="Work email" name="email" type="email" autoComplete="email" required />
      </Form>
    </>}
    <Link className="link inline-block mt-4" to="/">Back to sign in</Link>
  </div></main>;
}
