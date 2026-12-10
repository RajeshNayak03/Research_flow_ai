"use client";
import { useParams } from "next/navigation";
import { PageHeader } from "@/components/ui";
import { SourceLibrary } from "@/components/SourceLibrary";
import { useQuery } from "@tanstack/react-query";
import { getProject } from "@/lib/api";

export default function ProjectSources() {
  const { id } = useParams<{ id: string }>();
  const { data: project } = useQuery({ queryKey: ["project", id], queryFn: () => getProject(id) });
  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title="Sources" sub={`Documents, web pages and datasets in “${project?.name ?? "this project"}”.`} />
      <SourceLibrary projectId={id} />
    </div>
  );
}
