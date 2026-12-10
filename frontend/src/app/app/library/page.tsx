"use client";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { PageHeader } from "@/components/ui";
import { SourceLibrary } from "@/components/SourceLibrary";

function Library() {
  const q = useSearchParams().get("q") ?? "";
  return <SourceLibrary key={q} initialQuery={q} />;
}

export default function LibraryPage() {
  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title="Library" sub="Every source across your projects, with its processing state." />
      <Suspense><Library /></Suspense>
    </div>
  );
}
