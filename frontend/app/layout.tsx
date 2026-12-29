import type { Metadata } from "next";
import WorkshopLayout from "@/components/WorkshopLayout";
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
        <WorkshopLayout>{children}</WorkshopLayout>
      </body>
    </html>
  );
}
