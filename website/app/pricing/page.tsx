"use client";

import { motion } from "framer-motion";
import { useState } from "react";
import Link from "next/link";
import { Check, X, Sparkles, Award, Users, ArrowRight } from "lucide-react";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";

const tiers = [
  {
    key: "starter",
    name: "Starter",
    monthly: 29,
    annual: 20,
    badge: null,
    accounts: 25,
    devices: 1,
    features: [
      { text: "25 accounts per session", check: true },
      { text: "1 device", check: true },
      { text: "CSV + TXT export", check: true },
      { text: "Manual 2FA only", check: true },
      { text: "Basic profile editor", check: true },
      { text: "Community Discord support", check: true },
      { text: "Proxy management", check: false },
      { text: "Team seats", check: false },
    ],
    cta: "Start Free Trial",
    popular: false,
  },
  {
    key: "pro",
    name: "Professional",
    monthly: 69,
    annual: 48,
    badge: "MOST POPULAR",
    accounts: 150,
    devices: 2,
    features: [
      { text: "150 accounts per session", check: true },
      { text: "2 devices", check: true },
      { text: "CSV + TXT export", check: true },
      { text: "TOTP auto-fill", check: true },
      { text: "SMS auto-prompt", check: true },
      { text: "Full profile editor", check: true },
      { text: "Email support (48hr)", check: true },
      { text: "Priority queue", check: true },
    ],
    cta: "Start Free Trial",
    popular: true,
  },
  {
    key: "agency",
    name: "Agency",
    monthly: 149,
    annual: 104,
    badge: null,
    accounts: 500,
    devices: 3,
    features: [
      { text: "500 accounts per session", check: true },
      { text: "3 devices", check: true },
      { text: "CSV + TXT + JSON export", check: true },
      { text: "All 2FA methods", check: true },
      { text: "Proxy management", check: true },
      { text: "3 team seats", check: true },
      { text: "Priority 24hr support", check: true },
      { text: "Dedicated onboarding", check: false },
    ],
    cta: "Start Free Trial",
    popular: false,
  },
];

const ltdTiers = [
  { key: "starter", name: "LTD Starter", price: 99, desc: "Starter features • 1 device • Lifetime access" },
  { key: "pro", name: "LTD Professional", price: 199, desc: "Pro features • 2 devices • Lifetime access" },
  { key: "agency", name: "LTD Agency", price: 399, desc: "Agency features • 3 devices • Lifetime access" },
];

export default function PricingPage() {
  const [annual, setAnnual] = useState(true);

  return (
    <main className="min-h-screen">
      <Navbar />

      <section className="pt-24 pb-12 lg:pt-32 lg:pb-16 bg-surface-bg">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <motion.h1
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-4xl sm:text-5xl font-bold text-text-primary mb-4"
          >
            Simple, honest pricing for <span className="text-forge-orange">serious operators</span>.
          </motion.h1>
          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="text-lg text-text-secondary max-w-2xl mx-auto"
          >
            Start free. Scale when you&apos;re ready. No hidden fees. 30-day money-back guarantee.
          </motion.p>

          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="mt-8 inline-flex items-center gap-2 p-1 bg-surface-card border border-surface-border rounded-full"
          >
            <button
              onClick={() => setAnnual(false)}
              className={`px-4 py-2 text-sm font-medium rounded-full transition-all ${
                !annual ? "bg-forge-orange text-white" : "text-text-secondary hover:text-text-primary"
              }`}
            >
              Monthly
            </button>
            <button
              onClick={() => setAnnual(true)}
              className={`px-4 py-2 text-sm font-medium rounded-full transition-all ${
                annual ? "bg-forge-orange text-white" : "text-text-secondary hover:text-text-primary"
              }`}
            >
              Annual <span className="ml-2 text-xs bg-forge-orange/20 text-forge-orange px-2 py-0.5 rounded-full">Save 30%</span>
            </button>
          </motion.div>
        </div>
      </section>

      <section className="py-12 lg:py-16 bg-surface-bg">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid lg:grid-cols-3 gap-6 max-w-6xl mx-auto">
            {tiers.map((tier, i) => (
              <motion.div
                key={tier.key}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 + i * 0.1 }}
                className={`relative p-6 lg:p-8 bg-surface-card border rounded-2xl transition-all ${
                  tier.popular
                    ? "border-forge-orange ring-2 ring-forge-orange/20 shadow-xl shadow-forge-orange/10 scale-102"
                    : "border-surface-border hover:border-forge-orange/30"
                }`}
              >
                {tier.badge && (
                  <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                    <span className="bg-forge-orange text-white text-xs font-bold px-3 py-1 rounded-full">
                      {tier.badge}
                    </span>
                  </div>
                )}

                <div className="text-center mb-6">
                  <h3 className="text-lg font-semibold text-text-primary mb-2">{tier.name}</h3>
                  <div className="flex items-baseline justify-center gap-1">
                    <span className="text-4xl font-bold text-text-primary">${annual ? tier.annual : tier.monthly}</span>
                    <span className="text-text-muted">/mo</span>
                  </div>
                  {annual && (
                    <p className="text-sm text-success mt-1">Billed ${annual ? tier.annual * 12 : tier.monthly * 12}/yr</p>
                  )}
                </div>

                <ul className="space-y-3 mb-8">
                  {tier.features.map((f, j) => (
                    <li key={j} className="flex items-start gap-3 text-sm">
                      {f.check ? (
                        <Check className="w-5 h-5 text-success flex-shrink-0 mt-0.5" />
                      ) : (
                        <X className="w-5 h-5 text-text-muted flex-shrink-0 mt-0.5" />
                      )}
                      <span className={f.check ? "text-text-secondary" : "text-text-muted line-through"}>
                        {f.text}
                      </span>
                    </li>
                  ))}
                </ul>

                <Link
                  href="/pricing"
                  className={`w-full py-3.5 text-center font-semibold rounded-full transition-all ${
                    tier.popular
                      ? "bg-forge-orange text-white hover:bg-forge-orange-dark shadow-lg shadow-forge-orange/25"
                      : "bg-surface-border text-text-primary hover:bg-surface-border/80"
                  }`}
                >
                  {tier.cta}
                </Link>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      <section className="py-16 lg:py-24 bg-surface-card/50 border-y border-surface-border/50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center max-w-3xl mx-auto mb-16"
          >
            <h2 className="text-3xl sm:text-4xl font-bold text-text-primary mb-4">
              🔥 LIFETIME LICENSES — Pay Once, Use Forever
            </h2>
            <p className="text-lg text-text-secondary">
              Limited slots available. Once gone, monthly/annual only.
            </p>
          </motion.div>

          <div className="grid md:grid-cols-3 gap-6 max-w-5xl mx-auto">
            {ltdTiers.map((t, i) => (
              <motion.div
                key={t.key}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: 0.4 + i * 0.1 }}
                className="p-6 bg-surface-card border border-surface-border rounded-xl hover:border-forge-orange/30 transition-colors"
              >
                <h3 className="font-semibold text-text-primary mb-1">{t.name}</h3>
                <div className="flex items-baseline gap-1 mb-4">
                  <span className="text-3xl font-bold text-forge-orange">${t.price}</span>
                  <span className="text-text-muted">one-time</span>
                </div>
                <p className="text-sm text-text-secondary mb-6">{t.desc}</p>
                <Link
                  href="/pricing"
                  className="w-full py-3 text-center font-medium bg-surface-border text-text-primary rounded-lg hover:bg-surface-border/80 transition-colors"
                >
                  Get Lifetime Access
                </Link>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      <section className="py-16 lg:py-24 bg-surface-bg">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center max-w-3xl mx-auto mb-16"
          >
            <h2 className="text-3xl sm:text-4xl font-bold text-text-primary mb-4">
              FREQUENTLY ASKED QUESTIONS
            </h2>
          </motion.div>

          <div className="max-w-3xl mx-auto space-y-4">
            {[
              { q: "Is there really no credit card required for the trial?", a: "Correct. Enter your email, download Forge, activate your trial key. No payment info until you decide to upgrade." },
              { q: "What happens when my account limit is hit mid-batch?", a: "Forge pauses and notifies you. You can upgrade instantly from inside the app and continue the batch without losing progress." },
              { q: "Can I upgrade or downgrade anytime?", a: "Yes. Upgrades take effect immediately (prorated). Downgrades take effect at next billing cycle." },
              { q: "Is there a team/agency white-label option?", a: "Agency and Enterprise plans support team seats. White-label branding (custom .exe name + logo) available on Enterprise." },
              { q: "What payment methods do you accept?", a: "All major credit/debit cards, PayPal, and crypto (BTC/USDC) via Enterprise request." },
              { q: "What systems does it run on?", a: "Windows 10 and Windows 11 (64-bit). Mac and Linux versions are on the roadmap for Q3 2026." },
            ].map((faq, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 10 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: 0.5 + i * 0.05 }}
                className="p-5 bg-surface-card border border-surface-border rounded-xl"
              >
                <h4 className="font-semibold text-text-primary mb-2">{faq.q}</h4>
                <p className="text-text-secondary text-sm">{faq.a}</p>
              </motion.div>
            ))}
          </div>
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
              Ready to build your SMTP infrastructure?
            </h2>
            <p className="text-lg text-text-secondary mb-8">
              Join 2,800+ email professionals. Start your free trial in 60 seconds.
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