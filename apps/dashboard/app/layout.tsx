import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "EVOLVEX dashboard", template: "%s · EVOLVEX" },
  description: "Read-only operations view of a local EVOLVEX API.",
  robots: { index: false, follow: false },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <a className="skip" href="#main">
          Skip to content
        </a>
        <header className="top">
          <div className="top-inner">
            <Link href="/" className="brand">
              EVOLVEX
            </Link>
            <nav aria-label="Main">
              <ul className="nav">
                <li>
                  <Link href="/">System health</Link>
                </li>
                <li>
                  <Link href="/skills">Skills</Link>
                </li>
              </ul>
            </nav>
            <span className="phase">Phase 0 · read-only</span>
          </div>
        </header>
        <main id="main" className="page">
          {children}
        </main>
      </body>
    </html>
  );
}
