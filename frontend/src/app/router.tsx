import { createBrowserRouter } from "react-router-dom";

import { SystemStatusCard } from "@/features/system-status";

import { AppLayout } from "./layout/AppLayout";

// Feature routes are added here as modules are built (risk queue, order detail, analytics).
export const router = createBrowserRouter([
  {
    path: "/",
    element: <AppLayout />,
    children: [{ index: true, element: <SystemStatusCard /> }],
  },
]);
