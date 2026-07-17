import Link from "next/link";

export default function Footer() {
  return (
    <footer className="border-t border-surface-border/50 bg-surface-bg py-12">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
          <div>
            <h3 className="font-bold text-lg text-forge-orange mb-3">GmailSMTPForge</h3>
            <p className="text-sm text-text-secondary">
              The fastest way to build Gmail SMTP infrastructure at scale.
            </p>
          </div>
          <div>
            <h4 className="font-semibold text-sm text-text-primary mb-3">Product</h4>
            <ul className="space-y-2 text-sm text-text-secondary">
              <li><Link href="/features" className="hover:text-text-primary">Features</Link></li>
              <li><Link href="/pricing" className="hover:text-text-primary">Pricing</Link></li>
              <li><Link href="/download" className="hover:text-text-primary">Download</Link></li>
              <li><a href="https://status.gmailsmtpforge.com" className="hover:text-text-primary">Status</a></li>
            </ul>
          </div>
          <div>
            <h4 className="font-semibold text-sm text-text-primary mb-3">Company</h4>
            <ul className="space-y-2 text-sm text-text-secondary">
              <li><Link href="/about" className="hover:text-text-primary">About</Link></li>
              <li><Link href="/affiliates" className="hover:text-text-primary">Affiliates</Link></li>
              <li><Link href="/changelog" className="hover:text-text-primary">Changelog</Link></li>
              <li><Link href="/contact" className="hover:text-text-primary">Contact</Link></li>
            </ul>
          </div>
          <div>
            <h4 className="font-semibold text-sm text-text-primary mb-3">Resources</h4>
            <ul className="space-y-2 text-sm text-text-secondary">
              <li><Link href="/blog" className="hover:text-text-primary">Blog</Link></li>
              <li><Link href="/docs" className="hover:text-text-primary">Documentation</Link></li>
              <li><a href="https://discord.gg/gmailsmtpforge" className="hover:text-text-primary">Discord</a></li>
              <li><Link href="/compare/vs-manual-setup" className="hover:text-text-primary">Compare</Link></li>
            </ul>
          </div>
        </div>

        <div className="mt-8 pt-8 border-t border-surface-border/50 flex flex-col sm:flex-row justify-between items-center gap-4 text-xs text-text-muted">
          <div className="flex gap-4">
            <Link href="/legal/privacy-policy" className="hover:text-text-secondary">Privacy</Link>
            <Link href="/legal/terms-of-service" className="hover:text-text-secondary">Terms</Link>
            <Link href="/legal/refund-policy" className="hover:text-text-secondary">Refund Policy</Link>
          </div>
          <p>&copy; 2026 Forge Labs LLC. All rights reserved.</p>
        </div>
      </div>
    </footer>
  );
}