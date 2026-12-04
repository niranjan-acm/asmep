import { Button, Input } from "@platform/ui";
import { useState } from "react";

/** Approve / Reject with an optional note. Reject asks for the note first. */
export function Decision({ busy, onDecide }: { busy: boolean; onDecide: (approve: boolean, note: string) => void }) {
  const [rejecting, setRejecting] = useState(false);
  const [note, setNote] = useState("");
  if (rejecting) {
    return (
      <span className="row">
        <Input aria-label="Reason for rejecting" placeholder="Reason (optional)" value={note} onChange={(e) => setNote(e.target.value)} style={{ minWidth: 180 }} />
        <Button small variant="danger" disabled={busy} onClick={() => onDecide(false, note)}>Confirm reject</Button>
        <Button small variant="ghost" onClick={() => setRejecting(false)}>Back</Button>
      </span>
    );
  }
  return (
    <span className="row">
      <Button small variant="primary" disabled={busy} onClick={() => onDecide(true, "")}>Approve</Button>
      <Button small disabled={busy} onClick={() => setRejecting(true)}>Reject</Button>
    </span>
  );
}
