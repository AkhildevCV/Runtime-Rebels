import { Component } from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";

export default class ErrorBoundary extends Component {
  state = { hasError: false };

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  render() {
    if (!this.state.hasError) return this.props.children;
    return <main className="min-h-screen grid place-items-center bg-[var(--bg-primary)] p-6 text-white">
      <section className="max-w-md rounded-2xl border border-red-500/30 bg-[var(--card-bg)] p-7 text-center shadow-2xl">
        <AlertTriangle className="mx-auto text-red-400" size={30} />
        <h1 className="mt-4 text-xl font-semibold">Something went wrong</h1>
        <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">SentinelChain could not display this screen. Refresh to safely try again.</p>
        <button type="button" onClick={() => window.location.reload()} className="mt-6 inline-flex items-center gap-2 rounded-xl bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-cyan-400">
          <RefreshCw size={16} /> Refresh application
        </button>
      </section>
    </main>;
  }
}
