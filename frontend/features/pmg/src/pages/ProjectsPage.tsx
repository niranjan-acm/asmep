import { apiFetch } from "@platform/api-client";
import { Button } from "@platform/ui";
import { useQuery, useQueryClient } from "@tanstack/react-query";

type Project = { id: string; code: string; name: string; status: string };
type Page<T> = { count: number; results: T[] };

export function ProjectsPage() {
  const qc = useQueryClient();
  const { data, isLoading, error } = useQuery({
    queryKey: ["pmg", "projects"],
    queryFn: () => apiFetch<Page<Project>>("/api/v1/pmg/projects/"),
  });

  if (isLoading) return <p>Loading…</p>;
  if (error) return <p>Failed to load projects.</p>;
  return (
    <section>
      <h1>Projects</h1>
      <Button onClick={() => qc.invalidateQueries({ queryKey: ["pmg", "projects"] })}>Refresh</Button>
      <ul>
        {data?.results.map((p) => (
          <li key={p.id}>
            {p.code} — {p.name} ({p.status})
          </li>
        ))}
      </ul>
    </section>
  );
}
