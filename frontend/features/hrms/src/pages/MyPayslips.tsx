import { DataTable, Empty, Loading, PageHeader, Panel, StatusBadge } from "@platform/ui";
import { useState } from "react";

import { useList } from "../api";
import { NeedsProfile, useAccess } from "../components/common";
import { money, monthName } from "../format";
import type { Payslip } from "../types";

export function PayslipDetail({ p }: { p: Payslip }) {
  return (
    <div className="grid-2">
      <div>
        <h2>Earnings</h2>
        <DataTable rows={p.breakdown.earnings} rowKey={(r) => r.name} columns={[
          { header: "Component", render: (r) => r.name }, { header: "Amount", numeric: true, render: (r) => money(r.amount) },
        ]} />
      </div>
      <div>
        <h2>Deductions</h2>
        <DataTable rows={p.breakdown.deductions} rowKey={(r) => r.name} empty={<p className="empty">No deductions.</p>} columns={[
          { header: "Component", render: (r) => r.name }, { header: "Amount", numeric: true, render: (r) => money(r.amount) },
        ]} />
      </div>
      <p className="muted">Paid {p.paid_days} of {p.total_days} days, loss of pay {p.lop_days} days.</p>
    </div>
  );
}

export function MyPayslips() {
  const { employee } = useAccess();
  const slips = useList<Payslip>("payslips", { employee: employee?.id }, !!employee);
  const [openId, setOpenId] = useState<string | null>(null);
  const open = slips.data?.find((s) => s.id === openId) ?? slips.data?.[0];

  return (
    <div className="stack">
      <PageHeader title="Payslips" subtitle="Published payslips appear here once HR releases them." />
      <NeedsProfile>
        {slips.isLoading ? <Loading /> : (slips.data?.length ?? 0) === 0 ? (
          <Panel><Empty title="No payslips yet" hint="You will see a payslip here after HR publishes your first one." /></Panel>
        ) : (
          <>
            <Panel flush>
              <DataTable
                rows={slips.data ?? []} rowKey={(r) => r.id} onRowClick={(r) => setOpenId(r.id)}
                columns={[
                  { header: "Month", render: (r) => <b>{monthName(r.period_month)} {r.period_year}</b> },
                  { header: "Paid days", numeric: true, render: (r) => `${r.paid_days} / ${r.total_days}` },
                  { header: "Gross", numeric: true, render: (r) => money(r.gross_earnings) },
                  { header: "Deductions", numeric: true, render: (r) => money(r.total_deductions) },
                  { header: "Net pay", numeric: true, render: (r) => <b>{money(r.net_pay)}</b> },
                  { header: "", render: (r) => <StatusBadge status={r.status} /> },
                ]}
              />
            </Panel>
            {open && <Panel title={`${monthName(open.period_month)} ${open.period_year}`} actions={<b>Net pay {money(open.net_pay)}</b>}><PayslipDetail p={open} /></Panel>}
          </>
        )}
      </NeedsProfile>
    </div>
  );
}
