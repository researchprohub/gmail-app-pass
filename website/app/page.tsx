"use client";

import { motion } from "framer-motion";
import Link from "next/link";
import { ArrowRight, CheckCircle2, Shield, Zap, Users, Star } from "lucide-react";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";

const logos = [
  { name: "Instantly", initial: "I" },
  { name: "Smartlead", initial: "S" },
  { name: "Lemlist", initial: "L" },
  { name: "Apollo", initial: "A" },
];

const stats = [
  { value: "4.2M", label: "App Passwords Created" },
  { value: "2,847", label: "Active Users" },
  { value: "52 min", label: "Avg / 100 Accounts" },
  { value: "4.9/5", label: "Average Rating" },
];

const features = [
  {
    icon: Zap,
    title: "One-Click Bulk App Passwords",
    desc: "Automated stealth browser creates app passwords for 100+ accounts while you do something else.",
  },
  {
    icon: Shield,
    title: "Intelligent 2FA Handling",
    desc: "Auto-fills TOTP codes, pauses for SMS/Google Prompt, supports backup codes — zero manual work.",
  },
  {
    icon: Users,
    title: "Live CSV + TXT Export",
    desc: "Each success written instantly. Import directly into Instantly, Smartlead, Lemlist, or any sender.",
  },
  {
    icon: Star,
    title: "Mass Profile Editor",
    desc: "Bulk-edit photos, names, signatures, and reply-to addresses across all accounts simultaneously.",
  },
];

export default function Homepage() {
  return (
    <main className="min-h-screen">
      <div className="bg-forge-orange/10 border-b border-forge-orange/20 py-2 text-center text-sm font-medium text-forge-orange">
        🔥 LIMITED LAUNCH: 40% off Pro plans — 3 days left &nbsp;|&nbsp; <Link href="/pricing" className="underline hover:text-forge-orange">Claim Offer →</Link>
      </div>

      <Navbar />

      <section className="relative pt-24 pb-16 lg:pt-32 lg:pb-24 overflow-hidden">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="text-center max-w-4xl mx-auto"
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.2, type: "spring" }}
              className="inline-flex items-center gap-2 bg-forge-orange/10 border border-forge-orange/20 text-forge-orange px-4 py-1.5 rounded-full text-sm font-medium mb-6"
            >
              <Star className="w-4 h-4" />
              Rated 4.9/5 by 2,800+ email marketers
            </motion.div>

            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold text-text-primary leading-[1.1] mb-6">
              Setup <span className="text-forge-orange">100 Gmail SMTP</span> Accounts in the Time It Takes One Coffee.
            </h1>

            <p className="text-lg sm:text-xl text-text-secondary max-w-2xl mx-auto mb-10">
              Automate Gmail App Password creation, bulk profile editing, and SMTP verification at scale —
              the infrastructure tool cold email agencies have been waiting for.
            </p>

            <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-16">
              <Link
                href="/pricing"
                className="group w-full sm:w-auto px-8 py-4 text-lg font-semibold bg-forge-orange text-white rounded-full hover:bg-forge-orange-dark transition-all shadow-lg shadow-forge-orange/25 flex items-center justify-center gap-2"
              >
                Start 7-Day Free Trial
                <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
              </Link>
              <Link
                href="#demo"
                className="w-full sm:w-auto px-8 py-4 text-lg font-medium text-text-primary bg-surface-card border border-surface-border rounded-full hover:bg-surface-card/80 transition-colors"
              >
                Watch 90s Demo
              </Link>
            </div>

            <p className="text-sm text-text-muted flex flex-wrap items-center justify-center gap-6">
              <span className="flex items-center gap-1"><CheckCircle2 className="w-4 h-4 text-success" /> No credit card required</span>
              <span className="flex items-center gap-1"><CheckCircle2 className="w-4 h-4 text-success" /> Windows 10/11</span>
              <span className="flex items-center gap-1"><CheckCircle2 className="w-4 h-4 text-success" /> 7-day free trial</span>
              <span className="flex items-center gap-1"><CheckCircle2 className="w-4 h-4 text-success" /> 30-day money-back guarantee</span>
            </p>
          </motion.div>

          <motion.div
            id="demo"
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4, duration: 0.6 }}
            className="mt-16 relative"
          >
            <div className="aspect-[16/9] max-w-4xl mx-auto rounded-xl overflow-hidden bg-surface-card border border-surface-border shadow-2xl">
              <div className="w-full h-full bg-gradient-to-br from-surface-card via-surface-border/50 to-surface-bg flex items-center justify-center relative">
                <div className="text-center p-8">
                  <div className="inline-flex items-center gap-2 bg-forge-orange/10 border border-forge-orange/20 text-forge-orange px-4 py-2 rounded-lg mb-4">
                    <span className="text-sm font-medium">▶ Product Demo</span>
                  </div>
                  <p className="text-text-secondary">Animated walkthrough: Import → Auto-process → Export</p>
                </div>
                <div className="absolute bottom-4 left-1/2 -translate-x-1/2 flex gap-2">
                  {[1,2,3].map(i => (
                    <div key={i} className="w-2 h-2 rounded-full bg-surface-border/50 animate-pulse" style={{animationDelay: `${i * 150}ms`}} />
                  ))}
                </div>
              </div>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.6 }}
            className="mt-12"
          >
            <p className="text-sm text-text-muted mb-4 uppercase tracking-wider">Trusted by teams at</p>
            <div className="flex flex-wrap items-center justify-center gap-8 opacity-60">
              {logos.map(l => (
                <div key={l.name} className="px-6 py-3 bg-surface-card border border-surface-border rounded-lg text-sm font-medium text-text-secondary">
                  {l.initial}
                </div>
              ))}
            </div>
          </motion.div>
        </div>
      </section>

      <section className="py-16 lg:py-24 bg-surface-card/50 border-y border-surface-border/50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {stats.map((s, i) => (
              <motion.div
                key={s.label}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.8 + i * 0.1 }}
                className="text-center p-6"
              >
                <div className="text-3xl sm:text-4xl lg:text-5xl font-bold text-forge-orange mb-1">{s.value}</div>
                <div className="text-text-secondary text-sm">{s.label}</div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      <section className="py-16 lg:py-24">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.5 }}
            className="text-center max-w-3xl mx-auto mb-16"
          >
            <h2 className="text-3xl sm:text-4xl font-bold text-text-primary mb-4">
              THE BRUTAL REALITY OF GMAIL SMTP SETUP IN 2026
            </h2>
            <p className="text-lg text-text-secondary">
              Setting up Gmail SMTP at scale is a manual nightmare. Each account needs: logging in →
              finding the App Password page → enabling 2FA → creating the password → copying it before
              the window closes → doing the exact same thing 49 more times.
            </p>
          </motion.div>

          <div className="grid md:grid-cols-3 gap-6">
            {[
              { icon: Zap, title: "8+ Hours", desc: "Manual setup time for 50 accounts" },
              { icon: Shield, title: "High Error Rate", desc: "One missed copy = password gone forever" },
              { icon: Users, title: "No Profile Consistency", desc: "Brand identity impossible at scale" },
            ].map((p, i) => (
              <motion.div
                key={p.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: 0.9 + i * 0.1 }}
                className="p-6 bg-surface-card border border-surface-border rounded-xl hover:border-forge-orange/30 transition-colors"
              >
                <p.icon className="w-6 h-6 text-forge-orange mb-3" />
                <h3 className="font-semibold text-text-primary mb-2">{p.title}</h3>
                <p className="text-text-secondary text-sm">{p.desc}</p>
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
              EVERYTHING YOU NEED TO BUILD GMAIL SMTP AT SCALE
            </h2>
            <p className="text-lg text-text-secondary">Every feature designed by email operators, for email operators.</p>
          </motion.div>

          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            {features.map((f, i) => (
              <motion.div
                key={f.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: 1.0 + i * 0.1 }}
                className="p-6 bg-surface-card border border-surface-border rounded-xl hover:border-forge-orange/30 transition-colors"
              >
                <f.icon className="w-6 h-6 text-forge-orange mb-3" />
                <h3 className="font-semibold text-text-primary mb-2">{f.title}</h3>
                <p className="text-text-secondary text-sm">{f.desc}</p>
              </motion.div>
            ))}
          </div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ delay: 1.4 }}
            className="text-center mt-12"
          >
            <Link
              href="/features"
              className="inline-flex items-center gap-2 px-6 py-3 text-lg font-medium text-forge-orange border border-forge-orange rounded-full hover:bg-forge-orange/10 transition-colors"
            >
              View All Features
              <ArrowRight className="w-5 h-5" />
            </Link>
          </motion.div>
        </div>
      </section>

      <section className="py-16 lg:py-24">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center max-w-3xl mx-auto mb-16"
          >
            <h2 className="text-3xl sm:text-4xl font-bold text-text-primary mb-4">
              WHAT REAL USERS SAY
            </h2>
          </motion.div>

          <div className="grid md:grid-cols-2 gap-6">
            {[
              { quote: "Set up 200 Gmail accounts in under 2 hours last night. The TOTP auto-fill is insane. This paid for itself on the first batch.", author: "Alex R.", role: "Cold Email Agency" },
              { quote: "Used to take my VA 3 days to set up 100 SMTP accounts. Now I do it myself in 90 minutes. Saves me $300/batch.", author: "Marcus T.", role: "Agency Owner, TX" },
              { quote: "The profile editor alone is worth the price. I brand all 50 accounts with custom photos and signatures in 8 minutes.", author: "Jennifer K.", role: "Outreach Pro" },
              { quote: "I sell 'done for you' SMTP setups as a service now. $200/client, 45 min of my time. Forge is basically my entire business.", author: "Dave M.", role: "Freelancer" },
            ].map((t, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: 1.1 + i * 0.1 }}
                className="p-6 bg-surface-card border border-surface-border rounded-xl"
              >
                <div className="flex gap-1 mb-3 text-warning">
                  {[1,2,3,4,5].map(n => <Star key={n} className="w-4 h-4 fill-current" />)}
                </div>
                <p className="text-text-secondary mb-4">"{t.quote}"</p>
                <div className="font-medium text-text-primary">{t.author}</div>
                <div className="text-sm text-text-muted">{t.role}</div>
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
              🔥 START YOUR 7-DAY FREE TRIAL TODAY
            </h2>
            <p className="text-lg text-text-secondary mb-8">
              Process your first 25 accounts free. Full Pro features. No credit card. No commitment.
            </p>
            <form className="flex flex-col sm:flex-row gap-4 justify-center max-w-md mx-auto">
              <input
                type="email"
                placeholder="your@email.com"
                className="flex-1 px-5 py-3 bg-surface-card border border-surface-border rounded-full text-text-primary placeholder-text-muted focus:outline-none focus:ring-2 focus:ring-forge-orange"
              />
              <Link
                href="/pricing"
                className="px-8 py-3 font-semibold bg-forge-orange text-white rounded-full hover:bg-forge-orange-dark transition-all shadow-lg shadow-forge-orange/20 whitespace-nowrap"
              >
                Start Free Trial
                <ArrowRight className="w-5 h-5 ml-2 inline-block" />
              </Link>
            </form>
            <p className="text-sm text-text-muted mt-4 flex items-center justify-center gap-4">
              <span className="flex items-center gap-1"><Shield className="w-4 h-4" /> 256-bit encrypted</span>
              <span className="flex items-center gap-1"><Zap className="w-4 h-4" /> Payments by Stripe</span>
              <span className="flex items-center gap-1"><CheckCircle2 className="w-4 h-4" /> No spam ever</span>
            </p>
          </motion.div>
        </div>
      </section>

      <Footer />
    </main>
  );
}