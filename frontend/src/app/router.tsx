import { createBrowserRouter } from "react-router-dom";

import { ApproachPage } from "@/features/approach";
import { DesignKitPage } from "@/features/design-kit";

import { AppLayout } from "./layout/AppLayout";
import { ComingSoonPage } from "./layout/ComingSoonPage";

// Feature routes are added here as modules are built.
export const router = createBrowserRouter([
  {
    path: "/",
    element: <AppLayout />,
    children: [
      { index: true, element: <ApproachPage /> },
      { path: "orders", element: <ComingSoonPage title="Orders" /> },
      { path: "insights", element: <ComingSoonPage title="Insights" /> },
      { path: "kit", element: <DesignKitPage /> },
      { path: "*", element: <ComingSoonPage title="Page not found" /> },
    ],
  },
]);
