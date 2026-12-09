import { Component, type ErrorInfo, type ReactNode } from "react";

import { ErrorMessage } from "./ErrorMessage";

interface Props {
  children: ReactNode;
}

interface State {
  error: Error | null;
}

/** Catches rendering errors so one broken component does not blank the whole app. */
export class ErrorBoundary extends Component<Props, State> {
  override state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  override componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error("Unhandled UI error", error, info.componentStack);
  }

  override render(): ReactNode {
    if (this.state.error) {
      return <ErrorMessage error={this.state.error} />;
    }
    return this.props.children;
  }
}
