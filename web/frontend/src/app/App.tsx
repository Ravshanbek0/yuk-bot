import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createBrowserRouter, RouterProvider } from "react-router";

import { ThemeProvider } from "../design/ThemeProvider";
import { I18nProvider } from "../i18n/I18nProvider";
import { ToastProvider } from "../ui/ToastProvider";
import { HomePage } from "../features/home/HomePage";
import { NotFoundPage } from "./NotFoundPage";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 30_000 } },
});

const router = createBrowserRouter([
  { path: "/", element: <HomePage /> },
  {
    // The design system page and its fixtures are fetched only when someone opens it.
    path: "/design",
    lazy: async () => ({ Component: (await import("../features/design/DesignPage")).DesignPage }),
  },
  { path: "*", element: <NotFoundPage /> },
]);

export function App() {
  return (
    <ThemeProvider>
      <I18nProvider>
        <ToastProvider>
          <QueryClientProvider client={queryClient}>
            <RouterProvider router={router} />
          </QueryClientProvider>
        </ToastProvider>
      </I18nProvider>
    </ThemeProvider>
  );
}
