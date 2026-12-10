"use client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MotionConfig } from "motion/react";
import { useEffect, useState, type ReactNode } from "react";
import { useApp } from "@/lib/store";

const SIZES = { sm: "15px", md: "16px", lg: "18px" } as const;

export function Providers({ children }: { children: ReactNode }) {
  const [client] = useState(() => new QueryClient({ defaultOptions: { queries: { staleTime: 60_000 } } }));
  const { theme, textSize, reduceMotion } = useApp();

  useEffect(() => {
    const root = document.documentElement;
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => root.classList.toggle("dark", theme === "dark" || (theme === "system" && media.matches));
    apply();
    media.addEventListener("change", apply);
    root.style.fontSize = SIZES[textSize];
    root.classList.toggle("reduce-motion", reduceMotion);
    return () => media.removeEventListener("change", apply);
  }, [theme, textSize, reduceMotion]);

  return (
    <QueryClientProvider client={client}>
      <MotionConfig reducedMotion={reduceMotion ? "always" : "user"}>{children}</MotionConfig>
    </QueryClientProvider>
  );
}
