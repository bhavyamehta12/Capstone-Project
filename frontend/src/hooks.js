import { useState, useEffect, createContext, useContext } from "react";
import { api } from "./api";
export const Context = createContext(null);
export const useDesk = () => useContext(Context);
export function useData(path) {
  const { revision } = useDesk();
  const [state, set] = useState({});
  useEffect(() => {
    let alive = true;
    const pending = setTimeout(
      () => {
        if (path)
          api(path)
            .then((data) => {
              if (alive) set({ path, data });
            })
            .catch((error) => {
              if (alive) set({ path, error });
            });
      },
      path && new URLSearchParams(path.split("?")[1]).get("q") ? 220 : 0,
    );
    return () => {
      clearTimeout(pending);
      alive = false;
    };
  }, [path, revision]);
  return path === state.path ? state : {};
}
import { useSearchParams } from "react-router-dom";
export function useList(path) {
  const [params, update] = useSearchParams();
  const query = new URLSearchParams(params);
  query.set("size", "12");
  function set(key, value) {
    const next = new URLSearchParams(params);
    if (!key) return update({});
    if (key !== "number") next.delete("number");
    if (value) next.set(key, value);
    else next.delete(key);
    update(next, { replace: true });
  }
  return { params, set, state: useData(path + "?" + query) };
}
