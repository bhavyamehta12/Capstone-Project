import { useState, useEffect } from "react";
export default function Ready() {
  const [state, set] = useState("Connecting…");
  async function check() {
    set("Connecting…");
    try {
      const data = await fetch("/api/health/ready");
      if ((await data.json()).database !== "connected") throw Error();
      set("PostgreSQL connected");
    } catch {
      set("Database unavailable");
    }
  }
  useEffect(() => {
    check();
  }, []);
  return (
    <main className="min-h-screen grid place-items-center">
      <section className="bg-white border border-slate-200 p-8 rounded-xl shadow-sm">
        <h1 className="font-bold text-2xl">AssetDesk</h1>
        <p role="status" className="my-4">
          {state}
        </p>
        <button
          className="bg-primary text-white px-4 py-2 rounded"
          onClick={check}
        >
          Retry
        </button>
      </section>
    </main>
  );
}
