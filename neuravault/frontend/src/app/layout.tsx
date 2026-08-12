import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "@/styles/globals.css";
import "@/styles/accessibility.css";
import "@/styles/mobile.css";
import { ThemeProvider } from "@/lib/theme";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { ToastProvider } from "@/components/Toast";
import { KeyboardShortcutsModal } from "@/components/KeyboardShortcutsModal";
import { SkipNavigation } from "@/components/SkipNavigation";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Neuravault - Your AI Knowledge OS",
  description: "Store everything. Forget nothing. Understand everything.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={inter.className}>
        <SkipNavigation />
        <ErrorBoundary>
          <ThemeProvider>
            <ToastProvider>
              {children}
              <KeyboardShortcutsModal />
            </ToastProvider>
          </ThemeProvider>
        </ErrorBoundary>
      </body>
    </html>
  );
}
