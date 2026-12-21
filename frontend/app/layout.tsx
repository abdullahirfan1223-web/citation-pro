import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CitationPro - Local SEO Agent",
  description: "Automated Local SEO Citation Builder & Client Demo Dashboard",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="antialiased min-h-screen">{children}</body>
    </html>
  );
}
