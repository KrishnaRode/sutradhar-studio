import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "./providers";
import { Shell } from "@/components/shell/Shell";

export const metadata: Metadata = {
  title: "Sutradhar Studio",
  description: "AI Solution Architect for Production-Ready Agentic Applications",
};

// Set the theme class before paint to avoid a flash.
const themeScript = `
(function(){try{
  var t = localStorage.getItem('sutradhar-theme') || 'dark';
  var d = t === 'system' ? (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark':'light') : t;
  document.documentElement.classList.toggle('light', d === 'light');
}catch(e){}})();
`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>
        <Providers>
          <Shell>{children}</Shell>
        </Providers>
      </body>
    </html>
  );
}
