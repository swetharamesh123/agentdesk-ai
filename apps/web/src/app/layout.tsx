import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { Nav } from "@/components/Nav";
import "./globals.css";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "AgentDesk — AI Support & Sales Copilot",
  description:
    "Production-style AI agent portfolio project: MCP tools, hybrid RAG, human approval, guardrails, evals and observability. Demo tenant: Afton Fitness (demo data).",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col bg-zinc-950 text-zinc-100">
        <Nav />
        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6">{children}</main>
        <footer className="border-t border-white/10 py-6 text-center text-xs text-zinc-500">
          AgentDesk portfolio project · Demo tenant: Afton Fitness · All catalogue prices and stock are demo data ·
          Mock LLM demo mode works with zero API keys
        </footer>
      </body>
    </html>
  );
}
