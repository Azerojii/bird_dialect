import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Bird Dialect Atlas",
  description:
    "AI-powered classifier for White-crowned Sparrow (Zonotrichia leucophrys) regional dialects",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#0f172a] text-slate-100 antialiased">{children}</body>
    </html>
  );
}
