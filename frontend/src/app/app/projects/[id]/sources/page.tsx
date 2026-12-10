"use client";
import { useParams } from "next/navigation";
import { PageHeader } from "@/components/ui";
import { SourceLibrary } from "@/components/SourceLibrary";
import { PROJECTS } from "@/lib/mock-data";

export default function ProjectSources() {
  const { id } = useParams<{ id: string }>();
  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title="Sources" sub={`Documents, web pages and datasets in “${PROJECTS.find((p) => p.id === id)?.name ?? "this project"}”.`} />
      <SourceLibrary projectId={id} />
    </div>
  );
}
