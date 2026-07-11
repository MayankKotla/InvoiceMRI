import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "MedBill Guard",
  description: "AI-assisted medical bill anomaly & fraud scanner",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="min-h-screen flex flex-col">
          <header className="border-b bg-white">
            <div className="max-w-5xl mx-auto px-6 py-4 flex items-center justify-between">
              <a href="/" className="text-xl font-semibold text-gray-900">
                MedBill <span className="text-emerald-700">Guard</span>
              </a>
              <span className="text-xs text-gray-500">
                Informational tool — not medical, legal, or financial advice
              </span>
            </div>
          </header>
          <main className="flex-1">{children}</main>
          <footer className="border-t bg-white py-4">
            <div className="max-w-5xl mx-auto px-6 text-xs text-gray-500">
              MedBill Guard does not store your documents beyond this session. Flags are
              "worth asking about," not fraud determinations.
            </div>
          </footer>
        </div>
      </body>
    </html>
  );
}
