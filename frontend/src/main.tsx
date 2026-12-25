// TRACE: M0-FN-05 -> docs/modules/M0-kernel-studio/functional.md

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./kernel/styles.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
