import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "@platform/api-client";
import { HR, qs } from "../api";
import { ErrorNote, useAccess } from "../components/common";
import { StartPreOnboarding } from "../components/StartPreOnboarding";
import { PreOnboardingDetails } from "../components/PreOnboardingDetails";
import type { OnboardingRow } from "../types";
import "./interview.css";

const url = HR + "/onboarding-cases/";
type Page = { count: number; total: number; reserved: number; results: OnboardingRow[] };

export function PreOnboarding() {
  const [params] = useSearchParams();
  return <Cases key={params.toString()} application={params.get("application") || ""} offer={params.get("offer") || ""} />;
}

function Cases({ application, offer }: { application: string; offer: string }) {
  const { me, can } = useAccess();
  const scope = [me?.user.id, me?.active_assignment_id].join("/");
  const client = useQueryClient();
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState("");
  const [term, setTerm] = useState("");
  const [search, setSearch] = useState("");
  const [message, setMessage] = useState("");
  const suffix = qs({ page, search, status, application });
  const query = useQuery({
    queryKey: ["hrms", "onboarding-cases", scope, suffix], retry: false, gcTime: 0,
    queryFn: ({ signal }) => apiFetch<Page>(url + suffix, { signal }),
  });
  const write = useMutation({
    retry: false, gcTime: 0,
    mutationFn: ({ path, json }: { path: string; json: object }) =>
      apiFetch<OnboardingRow>(url + path + "/", { method: "POST", json }),
    onMutate: () => setMessage(""),
    onSuccess: async row => {
      setMessage(row.code + " · " + row.status.replaceAll("_", " "));
      setPage(1);
      await Promise.all(["onboarding-cases", "onboarding-preview", "jobs", "applicants", "job-applications",
        "employees", "offers", "candidates", "vacancy-choices"].map(key =>
          client.invalidateQueries({ queryKey: ["hrms", key] })));
    },
  });
  const data = query.data;
  return <section className="interviews">
    <header className="iv-bar">
      <h1>Pre-Onboarding</h1>
      {application && <Link to="/hrms/pre-onboarding">All cases</Link>}
      <Link to="/hrms/offers">Offers</Link>
      <button disabled={query.isFetching} onClick={() => void query.refetch()}>Refresh</button>
    </header>
    {!application && <form className="iv-bar iv-filter" onSubmit={e => {
      e.preventDefault(); setPage(1); setSearch(term.trim());
    }}>
      <input type="search" aria-label="Search cases" placeholder="Name, code, company, department or vacancy"
        maxLength={160} value={term} onChange={e => setTerm(e.target.value)} />
      <select aria-label="Status" value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
        <option value="">All statuses</option>
        <option value="initiated">Initiated</option>
        <option value="cancelled">Cancelled</option>
        <option value="no_show">No show</option>
      </select>
      <button className="iv-primary">Search</button>
    </form>}
    <ErrorNote error={query.error ?? write.error} />
    {message && <p role="status">{message}</p>}
    {query.isLoading && <p>Loading cases…</p>}
    {data && !query.error && <>
      {!application && <p>{data.total} total cases · {data.reserved} reserved openings · {data.total - data.reserved} activated or released</p>}
      {!data.count && (application && offer && can("onboarding.start")
        ? <StartPreOnboarding application={application} offer={offer} scope={scope} busy={write.isPending}
            submit={json => write.mutate({ path: "start", json })} />
        : <p>No matching cases. Start pre-onboarding from an accepted offer.</p>)}
      {data.results.map(row => <PreOnboardingDetails key={row.id + row.status} row={row} scope={scope}
        busy={write.isPending} end={(action, reason) => write.mutate({ path: row.id + "/" + action, json: { reason } })} />)}
      {data.count > 15 && <div className="iv-bar">
        <button disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
        <span>Page {page}</span>
        <button disabled={page * 15 >= data.count} onClick={() => setPage(page + 1)}>Next</button>
      </div>}
    </>}
  </section>;
}
