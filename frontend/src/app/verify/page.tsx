"use client";
import Link from "next/link";
import { Suspense, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Card } from "@/components/ui";
import { verifyEmail } from "@/lib/api";

function Verify() {
  const token = useSearchParams().get("token") ?? "";
  const [state, setState] = useState<{ ok: boolean; text: string } | null>(null);
  const sent = useRef(false); // a link works once; don't spend it twice in development's double effect
  useEffect(() => {
    if (sent.current) return;
    sent.current = true;
    if (!token) return setState({ ok: false, text: "This page needs the link from the confirmation email." });
    verifyEmail(token).then(() => setState({ ok: true, text: "Your email address is confirmed." }),
      (e) => setState({ ok: false, text: (e as Error).message }));
  }, [token]);
  return (
    <main id="main" className="grid min-h-dvh place-items-center px-4 py-10">
      <Card className="w-full max-w-sm">
        <h1 className="text-2xl font-semibold">Confirm your email</h1>
        <p role={state?.ok === false ? "alert" : "status"} className="mt-4 text-sm">{state?.text ?? "Checking the link…"}</p>
        <p className="mt-4 text-sm"><Link className="text-primary underline" href="/app">Go to ResearchFlow</Link></p>
      </Card>
    </main>
  );
}

export default function Page() {
  return <Suspense><Verify /></Suspense>;
}
