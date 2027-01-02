import { displayTimestamp } from "@platform/ui";
import { useState } from "react";

import { useResumeFile, useResumePreview } from "../api";
import { ErrorNote } from "../components/common";
import type { CandidateDetail, ResumePreview, ResumeVersion } from "../types";

type Props = {
  candidate?: CandidateDetail;
  onFile: (file?: File) => void;
  onSuggestions: (result: ResumePreview) => void;
  pending: (busy: boolean) => void;
};

export function ResumeReview({ candidate, onFile, onSuggestions, pending }: Props) {
  const read = useResumeFile();
  const parse = useResumePreview();
  const [issue, setIssue] = useState("");
  const [attached, setAttached] = useState("");
  const busy = read.isPending || parse.isPending;

  function inspect(file: File, attach: boolean) {
    setIssue("");
    if (attach) { onFile(); setAttached(""); }
    parse.reset();
    if (!/\.(pdf|docx)$/i.test(file.name) || !file.size || file.size > 5 * 1024 * 1024) {
      setIssue("Choose a PDF or DOCX up to 5 MiB.");
      return;
    }
    pending(true);
    parse.mutate(file, {
      onSuccess: (data) => {
        if (attach) { onFile(file); setAttached(file.name); onSuggestions(data); }
      },
      onSettled: () => pending(false),
    });
  }

  function open(version: ResumeVersion, preview: boolean) {
    if (!candidate) return;
    read.mutate({ id: candidate.id, version: version.version }, { onSuccess: (blob) => {
      const name = "resume-v" + version.version + "." + version.extension;
      if (preview) return inspect(new File([blob], name), false);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = name;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } });
  }

  return <section className="cand-review">
    <h3>Resume</h3>
    <p>Optional · PDF or DOCX · 5 MiB maximum. Review suggestions before saving. No OCR.</p>
    <label>Upload resume &amp; auto-fill
      <input type="file" accept=".pdf,.docx" disabled={busy} onChange={(e) => {
        const file = e.target.files?.[0];
        e.target.value = "";
        if (file) inspect(file, true);
      }} />
    </label>
    {attached && <div className="cand-bar">New version · {attached}
      <button type="button" disabled={busy} onClick={() => { onFile(); setAttached(""); parse.reset(); }}>
        Detach file and keep fields
      </button></div>}
    {candidate?.resumes.map((v) => <div key={v.id} className="cand-bar">
      v{v.version} · {v.extension} · {displayTimestamp(v.created_at)}
      <button type="button" disabled={busy} onClick={() => open(v, true)}>Preview text</button>
      <button type="button" disabled={busy} onClick={() => open(v, false)}>Download</button>
    </div>)}
    {busy && <p role="status">Reading resume…</p>}
    <ErrorNote error={read.error ?? parse.error} />
    {issue && <p role="alert">{issue}</p>}
    {parse.data && <>
      {parse.data.warnings.map((w) => <p role="status" key={w}>{w}</p>)}
      {!!parse.data.missing.length && <p>Missing from resume · {parse.data.missing.join(", ")}</p>}
      <h4>Extracted text</h4><pre tabIndex={0}>{parse.data.preview || "No readable text."}</pre>
    </>}
  </section>;
}
