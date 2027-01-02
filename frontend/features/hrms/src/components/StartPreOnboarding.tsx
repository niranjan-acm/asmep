import { DateControl } from "@platform/ui";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@platform/api-client";
import { HR, qs } from "../api";
import { startSchema } from "../schemas/preOnboarding";
import type { OnboardingPreview } from "../types";
import { ErrorNote, useAccess } from "./common";

type Props = {
  application: string; offer: string; scope: string; busy: boolean;
  submit: (payload: object) => void;
};

export function StartPreOnboarding(props: Props) {
  const { application, offer, scope } = props;
  const { can } = useAccess();
  const [manager, setManager] = useState("");
  const [joining, setJoining] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const query = useQuery({
    queryKey: ["hrms", "onboarding-preview", scope, application, offer],
    gcTime: 0, retry: false,
    queryFn: ({ signal }) => apiFetch<OnboardingPreview>(
      HR + "/onboarding-cases/preview/" + qs({ application, offer }), { signal }),
  });
  const data = query.data;
  if (query.isLoading) return <p>Loading the accepted offer…</p>;
  if (!data || query.error) return <ErrorNote error={query.error} />;
  return <article>
    <h2>{data.name}</h2>
    <p>{data.email} · {data.company} · {data.designation}</p>
    <p>Branch {data.branch || "unassigned"} · Department {data.department || "unassigned"} · Grade {data.grade || "unassigned"} · {data.employment}</p>
    <p>Final annual CTC {data.annual ? "₹" + Number(data.annual).toLocaleString("en-IN") : "unavailable"}</p>
    <form onSubmit={event => {
      event.preventDefault();
      const parsed = startSchema.safeParse({ application, offer, manager: manager || null,
        joining: joining || data.joining, employee_code: code });
      if (!parsed.success) return setError("Review the employee code, manager and joining date.");
      setError("");
      if (window.confirm("Reserve one opening and create a draft profile for " + data.name + "?")) {
        props.submit(parsed.data);
      }
    }}>
      <fieldset disabled={props.busy}>
        <legend>Draft employee</legend>
        <p>Suggested employee code <strong>{data.code}</strong>. The system assigns the next available code when you save.</p>
        <div className="iv-bar">
          {can("onboarding.approve") && <label>Override code (optional)
            <input value={code} maxLength={32} onChange={e => setCode(e.target.value.toUpperCase())} />
          </label>}
          <label>Expected joining
            <DateControl type="date" required max={data.joining} value={joining || data.joining} onChange={e => setJoining(e.target.value)} />
          </label>
          <label>Reports to
            <select value={manager} onChange={e => setManager(e.target.value)}>
              <option value="">Unassigned</option>
              {data.managers.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
          </label>
        </div>
        <p>Starting pre-onboarding reserves a vacancy. Employee access stays disabled.</p>
        {error && <p role="alert">{error}</p>}
        <button className="iv-primary" type="submit">Start pre-onboarding</button>
      </fieldset>
    </form>
  </article>;
}
