import type { Metadata } from "next";
import "./globals.css";
import Gnb from "@/components/Gnb";
import { AuthProvider } from "@/lib/AuthContext";

export const metadata: Metadata = {
  title: "SentiTrack",
  description: "향 계열과 노트로 향수를 탐색하고, 시향 경험을 기록하는 SentiTrack",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ko">
      <body>
        <AuthProvider>
          <Gnb />
          {children}
        </AuthProvider>
      </body>
    </html>
  );
}
