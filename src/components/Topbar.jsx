import { useEffect, useState } from "react";
import {
  Search,
  Bell,
  User,
  Menu,
  Moon,
  Sun,
  Check,
  Settings,
  ChevronRight,
} from "lucide-react";
import { applyTheme, getTheme } from "../utils/theme";

export default function Topbar({
  onMenuToggle,
  onNavigate,
  repositories = [],
  onOpenRepository,
}) {
  const [isNotificationsOpen, setIsNotificationsOpen] = useState(false);
  const [isProfileOpen, setIsProfileOpen] = useState(false);
  const [theme, setTheme] = useState(getTheme);
  const [searchQuery, setSearchQuery] = useState("");

  const matchingRepositories = repositories.filter((repository) =>
    repository.name.toLowerCase().includes(searchQuery.trim().toLowerCase())
  );

  useEffect(() => {
    applyTheme(theme);
  }, [theme]);

  function openSettings() {
    setIsProfileOpen(false);
    onNavigate?.("Settings");
  }

  function selectRepository(repository) {
    setSearchQuery("");
    onOpenRepository?.(repository);
  }

  return (
    <header className="h-16 border-b border-[var(--border)] bg-[var(--bg-primary)]/80 backdrop-blur sticky top-0 z-10 flex items-center justify-between px-4 sm:px-6 lg:px-8">
      <div className="flex items-center gap-2 text-sm text-[var(--text-secondary)]">
        <button
          type="button"
          onClick={onMenuToggle}
          className="mr-1 rounded-lg p-1 text-white lg:hidden"
          aria-label="Open navigation"
        >
          <Menu size={21} />
        </button>

        <span className="relative flex h-2 w-2">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75" />
          <span className="relative inline-flex rounded-full h-2 w-2 bg-green-500" />
        </span>

        Live monitoring active
      </div>

      <div className="flex items-center gap-3 sm:gap-4">
        <div className="relative hidden md:block w-72">
          <div className="flex items-center gap-2 bg-[var(--card-bg)] border border-[var(--border)] rounded-xl px-3 py-2">
            <Search size={16} className="text-[var(--text-secondary)]" />

            <input
              type="text"
              value={searchQuery}
              onChange={(event) => setSearchQuery(event.target.value)}
              placeholder="Search repositories..."
              className="bg-transparent outline-none text-sm text-white placeholder:text-[var(--text-secondary)] w-full"
            />
          </div>

          {searchQuery.trim() && (
            <div className="absolute right-0 top-12 z-30 w-full overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--card-bg)] shadow-2xl">
              {matchingRepositories.length > 0 ? (
                matchingRepositories.map((repository) => (
                  <button
                    key={repository.name}
                    type="button"
                    onClick={() => selectRepository(repository)}
                    className="block w-full border-b border-[var(--border)] px-4 py-3 text-left last:border-0 hover:bg-white/5"
                  >
                    <p className="text-sm font-medium">{repository.name}</p>
                    <p className="mt-1 text-xs text-[var(--text-secondary)]">
                      {repository.branch} · {repository.status}
                    </p>
                  </button>
                ))
              ) : (
                <p className="px-4 py-3 text-sm text-[var(--text-secondary)]">
                  No repositories found.
                </p>
              )}
            </div>
          )}
        </div>

        <button
          type="button"
          onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          className="w-9 h-9 rounded-xl bg-[var(--card-bg)] border border-[var(--border)] flex items-center justify-center text-[var(--text-secondary)] hover:text-white transition-colors"
          aria-label={`Switch to ${
            theme === "dark" ? "light" : "dark"
          } theme`}
        >
          {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
        </button>

        <div className="relative">
          <button
            type="button"
            onClick={() => {
              setIsNotificationsOpen((open) => !open);
              setIsProfileOpen(false);
            }}
            className="w-9 h-9 rounded-xl bg-[var(--card-bg)] border border-[var(--border)] flex items-center justify-center text-[var(--text-secondary)] hover:text-white transition-colors"
            aria-expanded={isNotificationsOpen}
            aria-label="Open notifications"
          >
            <Bell size={16} />
          </button>

          {isNotificationsOpen && (
            <section className="absolute right-0 top-12 z-30 w-80 rounded-2xl border border-[var(--border)] bg-[var(--card-bg)] p-4 shadow-2xl">
              <h2 className="font-semibold">Notifications</h2>

              <div className="mt-3 flex gap-3 rounded-xl bg-cyan-500/10 p-3 text-sm">
                <Check size={17} className="shrink-0 text-cyan-300" />

                <div>
                  <p>Latest security scan completed</p>
                  <p className="mt-1 text-xs text-[var(--text-secondary)]">
                    Your workspace is up to date.
                  </p>
                </div>
              </div>
            </section>
          )}
        </div>

        <div className="relative">
          <button
            type="button"
            onClick={() => {
              setIsProfileOpen((open) => !open);
              setIsNotificationsOpen(false);
            }}
            className="w-9 h-9 rounded-xl bg-cyan-500/15 flex items-center justify-center text-cyan-400 hover:bg-cyan-500/25 transition-colors"
            aria-expanded={isProfileOpen}
            aria-label="Open profile menu"
          >
            <User size={16} />
          </button>

          {isProfileOpen && (
            <section className="absolute right-0 top-12 z-30 w-72 overflow-hidden rounded-2xl border border-[var(--border)] bg-[var(--card-bg)] shadow-2xl">
              <div className="flex items-center gap-3 border-b border-[var(--border)] p-4">
                <div className="grid h-10 w-10 place-items-center rounded-xl bg-cyan-500/15 text-cyan-300">
                  <User size={18} />
                </div>

                <div>
                  <p className="text-sm font-semibold">Security Admin</p>
                  <p className="mt-0.5 text-xs text-[var(--text-secondary)]">
                    admin@sentinelchain.dev
                  </p>
                </div>
              </div>

              <div className="p-2">
                <button
                  type="button"
                  onClick={openSettings}
                  className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm hover:bg-white/5"
                >
                  <Settings
                    size={16}
                    className="text-[var(--text-secondary)]"
                  />
                  Workspace settings
                  <ChevronRight
                    size={16}
                    className="ml-auto text-[var(--text-secondary)]"
                  />
                </button>
              </div>

              <p className="border-t border-[var(--border)] px-4 py-3 text-xs text-[var(--text-secondary)]">
                SentinelChain workspace
              </p>
            </section>
          )}
        </div>
      </div>
    </header>
  );
}