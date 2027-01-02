import { DateControl } from "@platform/ui";
import { useState } from "react";
import { useOfferSetup, useWriteOffer } from "../hooks/useOffers";
import { draftSchema, type OfferSetup } from "../schemas/offer";
import type { OfferLetter } from "../types";
import { ErrorNote, useAccess } from "./common";

export function OfferForm({ scope, application, prior }: {
  scope: string; application: string; prior?: OfferLetter;
}) {
  const setup = useOfferSetup(scope, application);
  if (!setup.data) return setup.error ? <ErrorNote error={setup.error} /> : <p>Loading candidate…</p>;
  return <Editor key={setup.data.proposal + setup.data.previous} setup={setup.data} prior={prior} />;
}

function Editor({ setup, prior }: { setup: OfferSetup; prior?: OfferLetter }) {
  const { can } = useAccess();
  const write = useWriteOffer();
  const [error, setError] = useState("");
  const [date, setDate] = useState(setup.offer_date);
  const [days, setDays] = useState(String(setup.validity));
  const [deadline, setDeadline] = useState(setup.deadline);
  function change(start: string, count: string) {
    setDate(start); setDays(count);
    const d = new Date(start);
    if (start && Number(count) >= 1 && Number(count) <= 365) {
      d.setUTCDate(d.getUTCDate() + Number(count));
      setDeadline(d.toISOString().slice(0, 10));
    }
  }
  const old = prior?.snapshot;
  const settings = !can("offer.approve");
  return <form className="ctc" onSubmit={e => {
    e.preventDefault();
    const values = new FormData(e.currentTarget);
    const result = draftSchema.safeParse({ ...setup, ...Object.fromEntries(values.entries()),
      configure: values.has("configure") });
    if (!result.success) return setError(result.error.issues[0]?.message ?? "Check the form.");
    setError(""); write.mutate({ data: result.data });
  }}>
    <h2>{setup.candidate} · {setup.company}</h2>
    <p>Final annual CTC ₹{Number(setup.annual).toLocaleString("en-IN")}</p>
    <fieldset disabled={write.isPending}>
      <legend>Offer details</legend>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,230px),1fr))", gap: 16 }}>
        {(["address", "designation", "department", "location", "manager"] as const).map(k =>
          <label key={k}>{k === "manager" ? "Reports to" : k.charAt(0).toUpperCase() + k.slice(1)}
            <input required name={k} defaultValue={old?.[k] || setup[k]} /></label>)}
        <label>Offer date<DateControl required type="date" name="offer_date" value={date}
          max={setup.offer_date} onChange={e => change(e.target.value, days)} /></label>
        <label>Acceptance deadline<DateControl required type="date" name="deadline" value={deadline}
          onChange={e => setDeadline(e.target.value)} /></label>
        <label>Join by<DateControl required type="date" name="joining" min={deadline} defaultValue={prior?.joining} /></label>
      </div>
      <label>Company introduction (optional)<textarea name="introduction" defaultValue={old?.introduction} /></label>
    </fieldset>
    <fieldset disabled={write.isPending}>
      <legend>Company defaults</legend>
      <label>Letterhead text<textarea name="letterhead" required readOnly={settings} defaultValue={setup.letterhead} /></label>
      <div className="iv-bar">
        <label>Reference prefix<input name="prefix" required readOnly={settings} defaultValue={setup.prefix} /></label>
        <label>Authorized signatory<input name="signatory" required readOnly={settings} defaultValue={setup.signatory} /></label>
        <label>Validity in days<input name="validity" type="number" required min="1" max="365" readOnly={settings}
          value={days} onChange={e => change(date, e.target.value)} /></label>
        <label>Monthly bonus from flexi (₹)<input required type="number" min="0" step="0.01" name="bonus"
          readOnly={settings} defaultValue={setup.bonus} /></label>
      </div>
      {!settings && <label><input type="checkbox" name="configure" defaultChecked={!setup.prefix} />
        Save these defaults for this company</label>}
    </fieldset>
    <p>The bonus reduces flexi by the same amount. Review the company identity and salary before issue.</p>
    {error && <p role="alert">{error}</p>}<ErrorNote error={write.error} />
    <button className="iv-primary" disabled={write.isPending}>{write.isPending ? "Preparing PDF…" : "Generate draft"}</button>
  </form>;
}
