import type { Metadata } from "next";
import Header from "@/components/Header";
import Footer from "@/components/Footer";
import "./globals.css";
import "./navigation.css";
import "./workspace.css";
import "./motion.css";

export const metadata: Metadata = {
  title: "Second Voice",
  description: "Record a thought, type a message or choose a phrase. Review your words before playing them aloud.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-surface text-on-surface font-body-md text-body-md antialiased min-h-screen">
        <Header />
        <main id="main" tabIndex={-1} className="w-full bg-surface min-h-[calc(100vh-200px)]">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
