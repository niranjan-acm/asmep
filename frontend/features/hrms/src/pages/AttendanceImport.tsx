import { Button, Input, Panel } from "@platform/ui";
import type { Run } from "../hooks/useAttendance";

export function AttendanceImport({run}: {run: Run}) {
  return <Panel title="Import punches">
    <p>Use an XLSX worksheet with two columns. Enter employee_code as text and timestamp as company local date and time or ISO with offset.</p>
    <p>Up to 5,000 punches and 2 MB. Exact duplicates are skipped. Invalid entries roll back the batch.</p>
    <form className="row" onSubmit={e=>{
      e.preventDefault();
      if (window.confirm("Import punches for this company?")) run("import",new FormData(e.currentTarget));
    }}>
      <Input aria-label="Punch workbook" name="upload" type="file" accept=".xlsx" required/>
      <Button type="submit">Import workbook</Button>
    </form>
  </Panel>;
}
