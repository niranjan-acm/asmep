import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useOffers } from "../hooks/useOffers";
import { ErrorNote, useAccess } from "./common";
import { OfferDetails } from "./OfferDetails";
import { OfferForm } from "./OfferForm";
import "../pages/interview.css";

export function OfferManagement() {
  const [params] = useSearchParams();
  const app = params.get("application") ?? "";
  return <Offers key={app} application={app} />;
}

function Offers({ application }: { application: string }) {
  const { can, me } = useAccess();
  const scope = [me?.user.id, me?.active_assignment_id].join("/");
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const query = useOffers(scope, application, page, search, status);
  const latest = query.data?.results[0];
  return <section className="interviews">
    <header className="iv-bar"><h1>Offers</h1>
      {application && <Link to="/hrms/offers">All offers</Link>}
      <Link to="/hrms/selected-candidates">Selected candidates</Link>
      <button onClick={() => void query.refetch()}>Refresh</button>
    </header>
    {!application && <div className="iv-bar">
      <input type="search" placeholder="Candidate or reference" aria-label="Search offers"
        value={search} onChange={e => { setSearch(e.target.value.trimStart()); setPage(1); }} />
      <select aria-label="Offer status" value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
        <option value="">All statuses</option>
        {["draft","issued","accepted","declined","expired","withdrawn","superseded"].map(s =>
          <option key={s} value={s}>{s}</option>)}
      </select>
    </div>}
    <ErrorNote error={query.error} />
    {query.isLoading && <p>Loading offers…</p>}
    {query.data && <>
      {application && page === 1 && can("offer.add") && (!latest || latest.status === "superseded") &&
        <OfferForm scope={scope} application={application} prior={latest} />}
      {!query.data.count && !application && <p>Start from a selected candidate with a finalized CTC.</p>}
      {query.data.results.map(row => <OfferDetails key={row.id + row.version} row={row} email={!!query.data?.email_enabled} />)}
      {query.data.count > 15 && <div className="iv-bar">
        <button disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</button>
        Page {page}
        <button disabled={page * 15 >= query.data.count} onClick={() => setPage(page + 1)}>Next</button>
      </div>}
    </>}
  </section>;
}
