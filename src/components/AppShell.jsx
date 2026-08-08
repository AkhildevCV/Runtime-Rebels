import { useState } from "react";
import Sidebar from "./Sidebar";
import Topbar from "./Topbar";

export default function AppShell({
  activePage,
  onNavigate,
  children,
  repositories,
  onOpenRepository,
}) {
  const [isMenuOpen, setIsMenuOpen] = useState(false);

  const navigate = (page) => {
    setIsMenuOpen(false);
    onNavigate(page);
  };

  return (
    <div className="flex min-h-screen bg-[var(--bg-primary)] text-white">
      <Sidebar
        active={activePage}
        onNavigate={navigate}
        isOpen={isMenuOpen}
        onClose={() => setIsMenuOpen(false)}
      />

      <div className="flex-1 min-w-0">
        <Topbar
          onMenuToggle={() => setIsMenuOpen(true)}
          onNavigate={navigate}
          repositories={repositories}
          onOpenRepository={onOpenRepository}
        />

        <main className="p-4 sm:p-6 lg:p-8 max-w-[1600px] mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}