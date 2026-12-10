"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { FileUp, MousePointerClick, SlidersHorizontal } from "lucide-react";
import { Button, Card, cx } from "@/components/ui";

const INTERESTS = ["Healthcare AI", "Economics", "Climate & energy", "Computer science", "Education", "Policy", "Business strategy"];
const STYLES = ["Concise answers", "Detailed reports", "Executive briefs"];

export default function Onboarding() {
  const router = useRouter();
  const [picked, setPicked] = useState<string[]>([]);
  const [style, setStyle] = useState(STYLES[0]);
  const done = () => router.push("/app?welcome=1");

  return (
    <main id="main" className="mx-auto max-w-2xl px-4 py-12">
      <h1 className="text-2xl font-semibold">Set up your workspace</h1>
      <p className="mt-1 text-muted">Optional. You can change this any time in Settings.</p>

      <ul className="mt-6 grid gap-3 sm:grid-cols-3">
        {[{ i: <FileUp />, t: "Add sources", d: "Upload PDFs or paste URLs into a project." },
          { i: <SlidersHorizontal />, t: "Pick a mode", d: "Quick answer for facts, deep research for reviews." },
          { i: <MousePointerClick />, t: "Inspect citations", d: "Click a number to see the exact passage." }].map((x) => (
          <li key={x.t}><Card className="h-full p-4"><span className="text-primary [&_svg]:size-5">{x.i}</span><p className="mt-2 font-medium">{x.t}</p><p className="text-sm text-muted">{x.d}</p></Card></li>
        ))}
      </ul>

      <fieldset className="mt-8">
        <legend className="font-medium">Research interests</legend>
        <div className="mt-3 flex flex-wrap gap-2">
          {INTERESTS.map((x) => {
            const on = picked.includes(x);
            return (
              <button key={x} type="button" aria-pressed={on} onClick={() => setPicked((p) => on ? p.filter((y) => y !== x) : [...p, x])}
                className={cx("min-h-10 rounded-full border px-4 text-sm", on ? "border-primary bg-primary text-primary-ink" : "border-line bg-surface hover:border-primary/50")}>{x}</button>
            );
          })}
        </div>
      </fieldset>

      <fieldset className="mt-6">
        <legend className="font-medium">Preferred output style</legend>
        <div className="mt-3 flex flex-wrap gap-4">
          {STYLES.map((x) => (
            <label key={x} className="flex min-h-10 items-center gap-2 text-sm">
              <input type="radio" name="style" checked={style === x} onChange={() => setStyle(x)} className="size-4 accent-[var(--primary)]" />{x}
            </label>
          ))}
        </div>
      </fieldset>

      <div className="mt-10 flex justify-between">
        <Button variant="ghost" onClick={done}>Skip</Button>
        <Button onClick={done}>Continue to dashboard</Button>
      </div>
    </main>
  );
}
