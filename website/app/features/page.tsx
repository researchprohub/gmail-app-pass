"use client";

import { motion } from "framer-motion";
import Link from "next/link";
import { ArrowRight, Eye, Key, User, Mail, Shield, FileText, Zap } from "lucide-react";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";

const featureBlocks = [
  {
    id: "stealth",
    icon: Eye,
    title: "Invisible to Google's Bot Detection",
    desc: "Regular browser automation gets flagged instantly. Forge uses CloakBrowser — a hardened Chromium build with 66 source-level C++ patches that spoof every detectable signal. Every account gets a unique, coherent browser fingerprint.",
    bullets: [
      "Per-account persistent browser profiles",
      "Random fingerprint seed per session",
      "Bézier curve mouse movement simulation",
      "Human-like typing with thinking pauses",
      "Optional proxy assignment per account",
      "Automatic timezone + locale alignment",
    ],
  },
  {
    id: "2fa",
    icon: Shield,
    title: "2FA That Never Blocks Your Batch",
    desc: "Stop losing batches to 2FA challenges. Forge auto-fills TOTP codes from your secret keys, detects SMS/Google Prompt screens, and supports backup codes — all without you touching the browser.",
    bullets: [
      "TOTP authenticator auto-fill (6-digit codes)",
      "SMS code detection with pause-and-prompt popup",
      "Google Prompt detection with polling",
      "Backup code support (marks consumed codes)",
      "120-second timeout with graceful skip",
      "Allows manual 2FA from a popup within the app",
    ],
  },
  {
    id: "passwords",
    icon: Key,
    title: "App Passwords Saved Before You Even Close the Window",
    desc: "Google warns you: copy the password NOW or it's gone forever. Forge extracts the 16-digit password the instant it appears — then clicks Done. Every password is saved to CSV and TXT before the next account starts.",
    bullets: [
      "Auto-enables 2-Step Verification if needed",
      "Navigates myaccount.google.com/apppasswords",
      "Handles password re-entry if prompted",
      "Custom app name per account",
      "Extracts password before clicking Done",
      "Handles Workspace admin restrictions gracefully",
    ],
  },
  {
    id: "profile",
    icon: User,
    title: "Profile Every Account in Under 8 Minutes",
    desc: "Bulk-edit profile photos, display names, email signatures, and reply-to addresses across all your accounts simultaneously. Use templates with variable substitution for mass personalization.",
    bullets: [
      "Profile photo upload with auto-resize",
      "Display name: same, template, or CSV mapping",
      "HTML signature editor with variable templates",
      "Reply-to address bulk assignment",
      "Template variables: {email}, {name}, {random_first}, {counter}",
      "Apply to all or selected accounts",
    ],
  },
  {
    id: "smtp",
    icon: Mail,
    title: "SMTP Verification Built Right In",
    desc: "Don't wait until your campaign goes out to discover a bad password. Forge tests every app password against smtp.gmail.com immediately — green checkmark or red error, right in the results table.",
    bullets: [
      "Tests smtp.gmail.com:587 with STARTTLS",
      "Optional self-send test email per account",
      "Results: CONNECTED, SENT, AUTH_FAILED, ERROR",
      "Pass/fail inline in the account table",
      "Test all, test selected, or test single",
      "Export test results alongside passwords",
    ],
  },
  {
    id: "export",
    icon: FileText,
    title: "Export Formats Built for Your Stack",
    desc: "Every successful app password is written immediately — even if the app crashes mid-batch, you never lose progress. CSV and TXT with configurable delimiters, ready for Instantly, Smartlead, Lemlist, and more.",
    bullets: [
      "Live-append: each success written instantly",
      "CSV: full metadata (email, password, app_password, status, proxy, 2FA method)",
      "TXT: email:app_password format for import",
      "Configurable delimiters",
      "SQLite backup for full history",
      "Exports ready for any SMTP tool",
    ],
  },
  {
    id: "stealth-2",
    icon: Zap,
    title: "Stealth Technology That Prevents Captchas",
    desc: "CloakBrowser doesn't solve CAPTCHAs — it prevents them from appearing. 66 C++ patches, random fingerprint per session, human simulation. Google sees a normal user. You see a green checkmark.",
    bullets: [
      "Self-hosted browser, no third-party services",
      "Canvas, WebGL, audio, font fingerprint spoofing",
      "GPU, screen, WebRTC, network timing randomization",
      "CDP automation signal masking",
      "Human interaction simulation (Bézier mouse, thinking pauses)",
      "Fresh, coherent identity per launch",
    ],
  },
];

export default function FeaturesPage() {
  return (
    <main className="min-h-screen">
      <Navbar />

      <section className="pt-24 pb-16 lg:pt-32 lg:pb-24 bg-surface-bg">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <motion.h1
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-4xl sm:text-5xl font-bold text-text-primary mb-4"
          >
            Everything You Need to Build <span className="text-forge-orange">Gmail SMTP</span> at Scale
          </motion.h1>
          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="text-lg text-text-secondary max-w-3xl mx-auto"
          >
            Every feature designed by email operators, for email operators. No fluff. Just tools that save you hours.
          </motion.p>
        </div>
      </section>

      <section className="py-8 lg:py-16 bg-surface-bg -mt-8">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 space-y-6">
          {featureBlocks.map((block, i) => (
            <motion.div
              key={block.id}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: 0.2 + i * 0.05 }}
              className="p-6 lg:p-8 bg-surface-card border border-surface-border rounded-2xl hover:border-forge-orange/20 transition-colors"
            >
              <div className="flex items-start gap-4">
                <div className="w-10 h-10 rounded-lg bg-forge-orange/10 border border-forge-orange/20 flex items-center justify-center flex-shrink-0">
                  <block.icon className="w-5 h-5 text-forge-orange" />
                </div>
                <div className="flex-1 min-w-0">
                  <h2 className="text-xl lg:text-2xl font-bold text-text-primary mb-3">{block.title}</h2>
                  <p className="text-text-secondary mb-6 leading-relaxed">{block.desc}</p>
                  <div className="grid sm:grid-cols-2 gap-2">
                    {block.bullets.map((b, j) => (
                      <div key={j} className="flex items-center gap-2 text-sm text-text-secondary">
                        <div className="w-1.5 h-1.5 rounded-full bg-forge-orange/60 flex-shrink-0" />
                        {b}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      </section>

      <section className="py-16 lg:py-24 bg-surface-card/50 border-y border-surface-border/50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="max-w-3xl mx-auto"
          >
            <h2 className="text-3xl sm:text-4xl font-bold text-text-primary mb-4">
              Ready to automate?
            </h2>
            <p className="text-lg text-text-secondary mb-8">
              Process your first 25 accounts free. No credit card required.
            </p>
            <Link
              href="/pricing"
              className="inline-flex items-center gap-2 px-8 py-4 text-lg font-semibold bg-forge-orange text-white rounded-full hover:bg-forge-orange-dark transition-all shadow-lg shadow-forge-orange/20"
            >
              Start Free Trial
              <ArrowRight className="w-5 h-5" />
            </Link>
          </motion.div>
        </div>
      </section>

      <Footer />
    </main>
  );
}