/*
 * File:    frontend/vite.config.ts
 * Project: AI Unit Test Generator
 * Purpose: Build configuration of the GUI (npm run build -> dist/, which the
 *          desktop window loads). For live editing run "npm run dev" and start
 *          the app with "python run.py --dev http://localhost:5173".
 */
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true },
  build: { outDir: "dist", chunkSizeWarningLimit: 1500 },
});
