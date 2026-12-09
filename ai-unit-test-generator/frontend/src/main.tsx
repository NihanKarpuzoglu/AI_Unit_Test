/*
 * File:    frontend/src/main.tsx
 * Project: AI Unit Test Generator
 * Purpose: Entry point of the GUI; mounts the React application.
 */
import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles.css";

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
