import { Component } from "react";
import BrandLogo from "../components/common/BrandLogo";

export function Recovery({ failed = false }) {
  return (
    <main className="recovery">
      <BrandLogo size="lg" />
      <h1>{failed ? "We couldn’t load this page" : "404 · Page not found"}</h1>
      <p>
        {failed
          ? "Reload to try again or return to the marketplace."
          : "Check the address or explore local work from the home page."}
      </p>
      {failed && (
        <button onClick={() => window.location.reload()}>Reload</button>
      )}{" "}
      <a className="primary-button" href="/">
        Go Home
      </a>
    </main>
  );
}
export class ErrorBoundary extends Component {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? <Recovery failed /> : this.props.children;
  }
}
