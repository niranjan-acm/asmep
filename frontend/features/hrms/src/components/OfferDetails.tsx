import { displayDate, displayTimestamp } from "@platform/ui";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useOfferFile, useWriteOffer } from "../hooks/useOffers";
import type { OfferLetter } from "../types";
import { ErrorNote, useAccess } from "./common";

export function OfferDetails({ row, email }: { row: OfferLetter; email: boolean }) {
  const { can } = useAccess();
  const file = useOfferFile(row.id);
  const write = useWriteOffer();
  const [preview, setPreview] = useState("");
  const [reason, setReason] = useState("");
  const [signed, setSigned] = useState<File>();
  const [error, setError] = useState("");
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);
  const data = row.snapshot;
  const approve = can("offer.approve");
  const edit = can("offer.edit");
  const history = "/hrms/offers?application=" + row.application;
  const converted = row.events.some(event => event.event === "onboarding_initiated");
  function download(kind: string, show = false) {
    file.mutate(kind, { onSuccess: blob => {
      const url = URL.createObjectURL(blob);
      if (show) return setPreview(url);
      const link = document.createElement("a");
      link.href = url;
      link.download = row.reference.replaceAll("/", "-") + "-" + kind + (kind === "docx" ? ".docx" : ".pdf");
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    } });
  }
  function decide(operation: string) {
    if (["decline","withdraw","revise","salary"].includes(operation) && !reason.trim()) {
      return setError("Enter a reason for this decision.");
    }
    const note = operation === "salary" || operation === "revise"
      ? "Supersede this version immediately and return the application to Selected?"
      : operation === "email" ? "Send the issued PDF to " + data.email + "?"
      : "Confirm " + operation + " for " + row.reference + "?";
    if (!window.confirm(note)) return;
    setError("");
    const payload = new FormData();
    payload.append("version", String(row.version));
    payload.append("operation", operation);
    payload.append("reason", reason);
    if (operation === "accept" && signed) payload.append("signed", signed);
    write.mutate({ id: row.id, data: payload, redirect: operation === "salary" ? "/hrms/ctc-calculation"
      : operation === "revise" ? history : undefined });
  }
  return <article>
    <div className="iv-bar">
      <h2>{data.candidate}</h2><span className="iv-status">{row.status}</span>
      <Link to={history}>{row.reference}</Link>
    </div>
    <p>{data.company} · {data.designation} · ₹{Number(data.annual).toLocaleString("en-IN")} annual · CTC revision {data.ctc_revision}</p>
    <p>Offer date {displayDate(String(row.offer_date ?? ""))} · Accept by {displayDate(String(row.deadline ?? ""))} · Join by {displayDate(String(row.joining ?? ""))}</p>
    <div className="iv-bar">
      <button onClick={() => preview ? setPreview("") : download("pdf", true)}>{preview ? "Hide preview" : "Preview PDF"}</button>
      <button onClick={() => download("pdf")}>Download PDF</button>
      <button onClick={() => download("docx")}>Download Word</button>
      {row.events.some(e => e.event === "accept") && <button onClick={() => download("signed")}>Signed PDF</button>}
    </div>
    {preview && <iframe src={preview} title="Offer PDF" width="100%" height="560" />}
    <ErrorNote error={file.error} />
    {row.status === "accepted" && can("onboarding.view") &&
      <Link to={"/hrms/pre-onboarding?application=" + row.application + "&offer=" + row.id}>
        {can("onboarding.start") && !converted ? "Start pre-onboarding" : "View pre-onboarding"}
      </Link>}
    {!converted && row.status !== "superseded" && <fieldset disabled={write.isPending}>
      <legend>Actions</legend>
      <label>Decision reason<textarea maxLength={600} value={reason} onChange={e => setReason(e.target.value)} /></label>
      {row.status === "issued" && edit && <div className="iv-bar">
        <label>Signed PDF (up to 5 MiB)<input type="file" accept=".pdf" onChange={e => setSigned(e.target.files?.[0])} /></label>
        <button disabled={!signed} onClick={() => decide("accept")}>Record acceptance</button>
        {email && <button onClick={() => decide("email")}>Email PDF</button>}
        <button onClick={() => decide("decline")}>Decline</button>
        <button onClick={() => decide("expire")}>Mark expired</button>
      </div>}
      {row.status === "accepted" && !row.verified &&
        <p>Final checks follow document submission in Pre-Onboarding.</p>}
      {row.verified && <p>Signed acceptance and verification complete.</p>}
      <div className="iv-bar">
        {row.status === "draft" && approve &&
          <button className="iv-primary" disabled={!preview} onClick={() => decide("issue")}>Issue after preview</button>}
        {approve && ["draft","issued","accepted"].includes(row.status) &&
          <button onClick={() => decide("withdraw")}>Withdraw</button>}
        {approve && can("offer.add") && <>
          <button onClick={() => decide("revise")}>Revise letter</button>
          {can("ctc.finalize") && can("ctc.save") && <button onClick={() => decide("salary")}>Revise salary</button>}
        </>}
      </div>
      {error && <p role="alert">{error}</p>}<ErrorNote error={write.error} />
    </fieldset>}
    <details><summary>History · Revision {row.revision}</summary>
      {row.events.map(e => <p key={e.at}>{displayTimestamp(e.at)} · {e.event} {e.reason}</p>)}
    </details>
  </article>;
}
