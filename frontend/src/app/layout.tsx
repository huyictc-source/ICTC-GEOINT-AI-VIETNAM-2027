import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ICTC GEOINT AI VIETNAM PROFESSIONAL 2027",
  description:
    "Nền tảng điều tra & định vị ảnh nguồn mở Việt Nam với kiến trúc 20 AI Agent, Vietnam Geo Brain, EXIF/ELA, NOAA Solar và OpenStreetMap GIS.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="vi" className="dark">
      <body className="min-h-screen antialiased selection:bg-cyan-500/30 selection:text-cyan-200">
        {children}
      </body>
    </html>
  );
}
