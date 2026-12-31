import { ApiError, errorMessage } from "@platform/api-client";
import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useState } from "react";
import { OnboardingSidebar, type Page } from "../components/OnboardingSidebar";
import { usePortal } from "../hooks/useOnboarding";
import { OnboardingDashboard } from "./OnboardingDashboard";
import { OnboardingInvitation, PasswordForm } from "./OnboardingInvitation";
import { OnboardingLogin } from "./OnboardingLogin";

const styles = `
.ob-portal {font:16px/1.5 Arial,sans-serif;color:#383838;background:#F5F6F8;height:100dvh;overflow:auto;}
.ob-portal * {font-family:Arial,sans-serif;box-sizing:border-box;}
.ob-portal h1,.ob-portal h2,.ob-portal a,.ob-portal summary {color:#010073;line-height:1.3;}
.ob-portal h1 {font-size:1.65rem;margin-top:0;}
.ob-portal h2 {font-size:1.2rem;}
.ob-portal .ob-wrap {max-width:1120px;margin:auto;display:grid;grid-template-columns:260px minmax(0,1fr);gap:20px;padding:24px;}
.ob-portal .ob-entry {max-width:500px;margin:6vh auto;padding:16px;}
.ob-portal nav,.ob-portal article {padding:22px;background:white;border-radius:10px;overflow-wrap:anywhere;align-self:start;}
.ob-portal section {background:#F5F6F8;padding:12px 20px;border-left:4px solid #010073;}
.ob-portal button,.ob-portal input {font-size:1rem;padding:10px 14px;border-radius:6px;border:1px solid #33338F;}
.ob-portal input {width:100%;display:block;margin:5px 0 18px;background:white;color:#383838;}
.ob-portal button {background:#010073;color:white;cursor:pointer;}
.ob-portal label {display:block;color:#010073;}
.ob-portal summary {font-weight:bold;padding:12px 0;cursor:pointer;}
.ob-portal nav button {display:block;width:100%;text-align:left;border:0;background:white;color:#010073;}
.ob-portal nav button[aria-current],.ob-portal nav button:hover:enabled {background:#010073;color:white;}
.ob-portal button:disabled {cursor:default;color:#383838;background:#F5F6F8;}
.ob-portal nav p {font-size:.9rem;margin:0 0 8px;}
.ob-portal [role=alert] {font-weight:bold;border-left:3px solid #33338F;padding:8px;}
@media(max-width:700px){.ob-portal .ob-wrap {grid-template-columns:1fr;padding:10px;}.ob-portal nav {order:2;}}
`;

export function OnboardingPortal({ invitation }: { invitation: string | null }) {
  const client = useQueryClient();
  const [invite, setInvite] = useState(invitation);
  const [token, setToken] = useState("");
  const [message, setMessage] = useState("");
  const [page, setPage] = useState<Page>("Dashboard");
  const exit = useCallback((note: string) => {
    setToken("");
    setPage("Dashboard");
    setMessage(note);
    client.removeQueries({ queryKey: ["restricted-onboarding"] });
  }, [client]);
  const { profile, offer, change, logout } = usePortal(token, exit);
  const data = profile.data;
  const fault = profile.error ?? offer.error ?? change.error;
  useEffect(() => {
    if (token && fault instanceof ApiError && [401,403].includes(fault.status)) {
      exit("Session expired or access revoked. Sign in again or contact HR.");
    }
  }, [fault, token, exit]);
  useEffect(() => {
    if (!token || !data) return;
    const timer = window.setTimeout(() => exit("Session expired. Sign in again."), Math.max(0, Date.parse(data.expires_at) - Date.now()));
    return () => window.clearTimeout(timer);
  }, [data, token, exit]);
  function enter(value: string) {
    setMessage("");
    setInvite(null);
    setToken(value);
  }
  return <main className="ob-portal">
    <style>{styles}</style>
    {!token ? <div className="ob-entry"><article>
      {message && <p role="status">{message}</p>}
      {invite ? <OnboardingInvitation token={invite} enter={enter} /> : <OnboardingLogin enter={enter} />}
    </article></div> : <div className="ob-wrap">
      <OnboardingSidebar page={page} select={setPage} logout={() => logout.mutate()} busy={logout.isPending} />
      <article>
        {profile.isLoading && <p>Loading profile…</p>}
        {profile.error && <p role="alert">{errorMessage(profile.error)} <button onClick={() => void profile.refetch()}>Retry</button></p>}
        {data && !profile.error && <>
          {page === "Dashboard" && <OnboardingDashboard profile={data} />}
          {page === "Offer letter" && <>
            <h1>Offer letter</h1>
            <p>{data.company} · {data.position}</p>
            <button disabled={offer.isPending} onClick={() => offer.mutate()}>Download offer PDF</button>
            {offer.error && <p role="alert">{errorMessage(offer.error)}</p>}
          </>}
          {page === "Change password" && <PasswordForm change pending={change.isPending} error={change.error}
            submit={(password, current) => change.mutate({ password, current })} />}
        </>}
      </article>
    </div>}
  </main>;
}
