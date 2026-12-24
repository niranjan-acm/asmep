import { useState } from "react";
import { useSearchParams } from "react-router-dom";

import { useCandidate, useCandidates } from "../api";
import { ErrorNote, useAccess } from "../components/common";
import { CandidateForm } from "./CandidateForm";
import "./candidate.css";

export function CandidateManagement({ job = "" }: { job?: string }) {
  const { me } = useAccess();
  const scope = [me?.user.id, me?.active_assignment_id].join("/");
  return <Directory key={scope + job} scope={scope} job={job} />;
}

function Directory({ scope, job }: { scope: string; job: string }) {
  const [, setParams] = useSearchParams();
  const [editing, setEditing] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [term, setTerm] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [message, setMessage] = useState("");
  const list = useCandidates(scope, search, status, page);
  const detail = useCandidate(scope, editing ?? "");

  if (editing !== null) return <section className="candidate">
    {editing && (!detail.data || detail.error) ? <>
      <button onClick={() => setEditing(null)}>Back</button>
      <ErrorNote error={detail.error} />
      {detail.isLoading && <p>Loading profile…</p>}
    </> : <CandidateForm key={editing} scope={scope} job={job} initial={editing ? detail.data : undefined}
      choose={setEditing} close={(notice) => {
        setEditing(null);
        setMessage(notice ?? "");
        if (notice) setPage(1);
      }} />}
  </section>;

  return <section className="candidate">
    <div className="cand-bar">
      <h2>{job ? "Find or add a candidate" : "Candidate Management"}</h2>
      {!job && <button onClick={() => setParams({ pipeline: "1" })}>Vacancy applications</button>}
      <button className="cand-main" onClick={() => setEditing("")}>+ Add candidate</button>
    </div>
    {job && <p>Open an existing profile to apply for this vacancy, or add a new candidate.</p>}
    {message && <p role="status">{message}</p>}
    <form className="cand-bar" onSubmit={(e) => { e.preventDefault(); setSearch(term.trim()); setPage(1); }}>
      <input type="search" aria-label="Search candidates" placeholder="Name, email, phone or company"
        value={term} onChange={(e) => setTerm(e.target.value)} />
      <select aria-label="Candidate status" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
        <option value="">All profiles</option><option value="draft">Draft</option>
        <option value="submitted">Submitted</option>
      </select>
      <button>Search</button>
    </form>
    <ErrorNote error={list.error} />
    {list.isLoading && <p>Loading candidates…</p>}
    {list.data && !list.error && <>
      <div className="cand-scroll"><table>
        <thead><tr><th>Candidate</th><th>Email</th><th>Phone</th><th>Company</th><th>Profile</th></tr></thead>
        <tbody>{list.data.results.map((row) => <tr key={row.id}>
          <td><button onClick={() => setEditing(row.id)}>{row.first_name} {row.middle_name} {row.last_name}</button></td>
          <td>{row.email || "—"}</td><td>{row.phone || "—"}</td><td>{row.current_company || "—"}</td>
          <td>{row.submitted ? "Submitted" : "Draft"}</td>
        </tr>)}</tbody>
      </table></div>
      {!list.data.count && <p>No matching candidate profiles.</p>}
      <div className="cand-bar">
        {list.data.count} profiles · Page {page}
        <button disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
        <button disabled={page * 15 >= list.data.count} onClick={() => setPage(page + 1)}>Next</button>
      </div>
    </>}
  </section>;
}
