import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "PRism — Multi-Agent PR Review",
  description: "Local-first multi-agent AI pull-request review dashboard",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body
        suppressHydrationWarning
        style={{ fontFamily: "system-ui, sans-serif", margin: 0, background: "#0b0f17", color: "#e5e7eb" }}
      >
        {children}
      </body>
    </html>
  );
}
