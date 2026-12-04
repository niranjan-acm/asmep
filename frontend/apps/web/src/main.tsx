import "@platform/ui/src/styles.css";

import { apiFetch } from "@platform/api-client";
import { AuthProvider, type Me } from "@platform/auth";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";

import { App } from "./app/App";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false, staleTime: 15_000 } },
});
window.addEventListener("pf:logout", () => queryClient.clear());

const loadProfile = () => apiFetch<Me>("/api/v1/hrms/me/");

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <AuthProvider loadProfile={loadProfile}>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  </React.StrictMode>,
);
