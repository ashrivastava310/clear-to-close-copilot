import { Outlet } from "react-router-dom";

/** Page shell: header, banner and the routed content. */
export function AppLayout() {
  return (
    <div className="app">
      <header className="app-header">
        <h1>Clear-to-Close Copilot</h1>
        <span className="badge">Synthetic data only</span>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
    </div>
  );
}
