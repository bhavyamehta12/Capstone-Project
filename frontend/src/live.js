import { useState, useEffect } from "react";
import { api } from "./api";
export function useLive(id, refresh) {
  const [status, set] = useState("Connecting");
  useEffect(() => {
    if (!id) return;
    let ws,
      closed = false,
      timer,
      delay = 500;
    function connect() {
      ws = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          "/ws/events",
      );
      ws.onmessage = (e) => {
        const msg = JSON.parse(e.data);
        if (msg.type === "ready") {
          set("Live");
          delay = 500;
          refresh();
        }
        if (
          [
            "ticket.changed",
            "asset.changed", "asset.request",
            "account",
            "scope.changed",
            "refresh",
          ].includes(msg.type)
        )
          refresh();
      };
      ws.onclose = async (e) => {
        if (closed) return;
        set("Reconnecting");
        if (e.code === 1008) {
          window.dispatchEvent(new Event("expired"));
          return;
        }
        try {
          await api("/auth/me");
        } catch (err) {
          if (err.status === 401) {
            window.dispatchEvent(new Event("expired"));
            return;
          }
        }
        if (!closed) {
          timer = setTimeout(connect, delay);
          delay = Math.min(delay * 2, 30000);
        }
      };
    }
    connect();
    const resume = () => {
      if (!document.hidden) refresh();
    };
    document.addEventListener("visibilitychange", resume);
    return () => {
      closed = true;
      clearTimeout(timer);
      ws?.close();
      document.removeEventListener("visibilitychange", resume);
    };
  }, [id, refresh]);
  return status;
}
