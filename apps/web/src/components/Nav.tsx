"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";

const LINKS = [
  { href: "/", label: "Home" },
  { href: "/chat", label: "Agent Chat" },
  { href: "/knowledge", label: "Knowledge" },
  { href: "/inbox", label: "Inbox" },
  { href: "/evals", label: "Evals" },
  { href: "/traces", label: "Traces" },
  { href: "/settings", label: "Settings" },
];

export function Nav() {
  const pathname = usePathname();
  const router = useRouter();
  const { isLoggedIn, ready, logout } = useAuth();

  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-zinc-950/85 backdrop-blur">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3 sm:px-6">
        <Link href="/" className="flex items-center gap-2 font-semibold tracking-tight text-white">
          <span aria-hidden className="grid h-8 w-8 place-items-center rounded-lg bg-emerald-400 font-bold text-zinc-950">A</span>
          AgentDesk
          <span className="hidden text-xs font-normal text-zinc-500 sm:inline">AI Support &amp; Sales Copilot</span>
        </Link>
        <nav aria-label="Primary" className="flex flex-wrap items-center gap-1 text-sm">
          {LINKS.map((link) => {
            const active = link.href === "/" ? pathname === "/" : pathname.startsWith(link.href);
            return (
              <Link key={link.href} href={link.href} aria-current={active ? "page" : undefined}
                    className={`rounded-lg px-3 py-1.5 transition ${active ? "bg-white/10 text-white" : "text-zinc-400 hover:bg-white/5 hover:text-zinc-100"}`}>
                {link.label}
              </Link>
            );
          })}
        </nav>
        <div className="ml-auto text-sm">
          {ready && isLoggedIn ? (
            <button onClick={() => { logout(); router.push("/"); }}
                    className="rounded-lg border border-white/15 px-3 py-1.5 text-zinc-200 transition hover:bg-white/10">
              Log out
            </button>
          ) : (
            <Link href="/login" className="rounded-lg bg-emerald-400 px-3 py-1.5 font-medium text-zinc-950 transition hover:bg-emerald-300">
              Demo login
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}

export function RequireAuth({ children }: { children: React.ReactNode }) {
  const { isLoggedIn, ready } = useAuth();
  if (!ready) return <p className="text-sm text-zinc-500">Loading…</p>;
  if (!isLoggedIn) {
    return (
      <div className="rounded-2xl border border-amber-500/30 bg-amber-500/10 p-6">
        <h2 className="font-semibold text-amber-100">Admin login required</h2>
        <p className="mt-1 text-sm text-amber-200/80">
          Use the seeded demo admin — <code className="rounded bg-black/30 px-1.5 py-0.5">admin@agentdesk.ai</code> /{" "}
          <code className="rounded bg-black/30 px-1.5 py-0.5">demo1234</code>
        </p>
        <Link href="/login" className="mt-4 inline-block rounded-lg bg-emerald-400 px-4 py-2 font-medium text-zinc-950 hover:bg-emerald-300">
          Go to login
        </Link>
      </div>
    );
  }
  return <>{children}</>;
}
