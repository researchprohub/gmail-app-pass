"use client";

import Link from "next/link";
import { useState } from "react";
import { Menu, X } from "lucide-react";

export default function Navbar() {
  const [open, setOpen] = useState(false);

  return (
    <nav className="sticky top-0 z-50 bg-surface-bg/80 backdrop-blur-md border-b border-surface-border/50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center justify-between h-16">
        <Link href="/" className="flex items-center gap-2 text-xl font-bold text-forge-orange">
          GmailSMTPForge
        </Link>

        <div className="hidden md:flex items-center gap-8 text-sm text-text-secondary">
          <Link href="/features" className="hover:text-text-primary transition-colors">Features</Link>
          <Link href="/pricing" className="hover:text-text-primary transition-colors">Pricing</Link>
          <Link href="/blog" className="hover:text-text-primary transition-colors">Blog</Link>
          <Link href="/docs" className="hover:text-text-primary transition-colors">Docs</Link>
        </div>

        <div className="hidden md:flex items-center gap-3">
          <Link href="/download" className="text-sm text-text-secondary hover:text-text-primary transition-colors">
            Login
          </Link>
          <Link
            href="/pricing"
            className="px-5 py-2 text-sm font-semibold bg-forge-orange text-white rounded-full hover:bg-forge-orange-dark transition-colors shadow-lg shadow-forge-orange/20"
          >
            Start Free
          </Link>
        </div>

        <button className="md:hidden text-text-primary" onClick={() => setOpen(!open)}>
          {open ? <X size={24} /> : <Menu size={24} />}
        </button>
      </div>

      {open && (
        <div className="md:hidden bg-surface-card border-t border-surface-border px-4 py-4 flex flex-col gap-3 text-sm">
          <Link href="/features" onClick={() => setOpen(false)}>Features</Link>
          <Link href="/pricing" onClick={() => setOpen(false)}>Pricing</Link>
          <Link href="/blog" onClick={() => setOpen(false)}>Blog</Link>
          <Link href="/docs" onClick={() => setOpen(false)}>Docs</Link>
          <Link
            href="/pricing"
            className="px-5 py-2 text-center font-semibold bg-forge-orange text-white rounded-full hover:bg-forge-orange-dark"
            onClick={() => setOpen(false)}
          >
            Start Free Trial
          </Link>
        </div>
      )}
    </nav>
  );
}