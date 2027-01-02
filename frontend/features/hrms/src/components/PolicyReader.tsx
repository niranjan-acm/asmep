import { useEffect, useState } from "react";
import { Button } from "@platform/ui";
import { saveFile } from "../hooks/useCompliance";
import type { Result } from "../schemas/compliance";

export function PolicyReader({ file }: { file: Result }) {
  const [url, setUrl] = useState("");
  useEffect(() => {
    const bytes = Uint8Array.from(atob(file.data ?? ""), c => c.charCodeAt(0));
    const src = URL.createObjectURL(new Blob([bytes], { type: "application/pdf" }));
    setUrl(src);
    return () => URL.revokeObjectURL(src);
  }, [file]);
  return (
    <>
      <Button onClick={() => saveFile(file)}>Download PDF</Button>
      {url && <iframe title="Policy document" src={url} width="100%" height="540" />}
    </>
  );
}
