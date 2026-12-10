import { createBrowserRouter } from "react-router-dom";

import { ApproachPage, OrdersPage } from "@/features/approach";
import { DesignKitPage } from "@/features/design-kit";
import { OrderDossierPage } from "@/features/order-dossier";

import { AppLayout } from "./layout/AppLayout";
import { ComingSoonPage } from "./layout/ComingSoonPage";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <AppLayout />,
    children: [
      { index: true, element: <ApproachPage /> },
      { path: "orders", element: <OrdersPage /> },
      { path: "orders/:orderNumber", element: <OrderDossierPage /> },
      { path: "insights", element: <ComingSoonPage title="Insights" /> },
      { path: "kit", element: <DesignKitPage /> },
      { path: "*", element: <ComingSoonPage title="Page not found" /> },
    ],
  },
]);
