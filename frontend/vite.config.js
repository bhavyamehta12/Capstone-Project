import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { fileURLToPath } from "node:url";
const target = process.env.API_TARGET || "http://127.0.0.1:8000";
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: {
    watch: { ignored: ["**/*.md", "**/tests/**"] },
    host: "127.0.0.1",
    strictPort: true,
    proxy: {
      "/api": { target, rewrite: (path) => path.slice(4) },
      "/ws": { target, ws: true },
    },
  },
});
