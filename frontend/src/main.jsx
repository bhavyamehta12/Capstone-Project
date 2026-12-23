import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import Ready from "./Ready";
import App from "./App";
import "@fontsource-variable/inter/index.css";
import "./index.css";
createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <Routes>
      <Route path="/diagnostics" element={<Ready />} />
      <Route path="*" element={<App />} />
    </Routes>
  </BrowserRouter>,
);
