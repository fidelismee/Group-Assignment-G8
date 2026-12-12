import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Built files go to ../static/dist so Flask serves them; no Node needed at run time.
export default defineConfig({
  plugins: [react()],
  base: "/static/dist/",
  build: { outDir: "../static/dist", emptyOutDir: true },
  server: { proxy: { "/api": "http://127.0.0.1:5000", "/download": "http://127.0.0.1:5000", "/update-server": "http://127.0.0.1:5000" } },
});
