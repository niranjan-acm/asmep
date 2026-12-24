import { useEffect, useId, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { apiFetch, errorMessage } from "@platform/api-client";
import { useQuery } from "@tanstack/react-query";
import { useAccess } from "../components/common";
import { HR, useEmployeeTemplateDownload, useList } from "../api";
import type { Employee, Named } from "../types";
import { EmployeeImport } from "./EmployeeImport";
import { EmployeeImportHistory } from "./EmployeeImportHistory";
import "./employee.css";

export function EmployeeDirectory() {
  const { me, can, isHr, admin } = useAccess();
  const go = useNavigate();
  const canDownload = can("employee.view") && can("employee.create");
  const companies = useList<Named>("companies", {}, isHr || canDownload);
  const soleCompany = canDownload && companies.data?.length === 1 ? companies.data[0].id : "";
  const [selection, setFilters] = useState({
    q: "",
    company: undefined as string | undefined,
    branch: "",
    department: "",
    status: "",
    profile_status: "",
  });
  const [page, setPage] = useState(1);
  // An explicit empty string means the user chose All Companies.
  const company = selection.company === "" || companies.data?.some((c) => c.id === selection.company)
    ? selection.company ?? ""
    : soleCompany;
  const filters = { ...selection, company };
  const templateCompany = filters.company || soleCompany;
  const query = new URLSearchParams({ ...filters, page: String(page), page_size: "25" });
  const list = useQuery({
    queryKey: ["hrms", "employees", "directory", me?.active_assignment_id, query.toString()],
    queryFn: ({ signal }) =>
      apiFetch<{ count: number; next: string | null; results: Employee[] }>(
        HR + "/employees/?" + query,
        { signal },
      ),
  });
  const [importOpen, setImportOpen] = useState(false);
  const [historyBatch, setHistoryBatch] = useState<string | null>(null);
  const importScope = [me?.user.id, me?.active_assignment_id].join("/");
  const download = useEmployeeTemplateDownload();
  const branches = useList<{ id: string; company: string; branch_name: string }>(
    "branches",
    {},
    isHr,
  );
  const departments = useList<Named & { company: string }>("departments", {}, isHr);
  function change(key: keyof typeof filters, value: string) {
    if (key === "company") download.reset();
    setPage(1);
    setFilters((prev) => ({
      ...prev,
      ...(key === "company" ? { branch: "", department: "" } : {}),
      [key]: value,
    }));
  }
  const select = (key: keyof typeof filters, title: string, items: [string, string][]) => (
    <select
      aria-label={title}
      value={filters[key]}
      disabled={key === "company" && download.isPending}
      onChange={(e) => change(key, e.target.value)}
    >
      <option value="">All {title}</option>
      {items.map(([id, text]) => (
        <option key={id} value={id}>
          {text}
        </option>
      ))}
    </select>
  );
  const match = (r: { company: string }) => !filters.company || r.company === filters.company;
  return (
    <section className="emp-work">
      <header>
        <h1>
          Employee Master <small>{list.data?.count ?? ""}</small>
        </h1>
        {can("employee.create") && (
          <div className="emp-template-actions">
            {canDownload && (
              <button
                type="button"
                disabled={!templateCompany || download.isPending || companies.isError}
                aria-busy={download.isPending}
                onClick={() => download.mutate(templateCompany)}
              >
                {download.isPending ? "Downloading…" : "Download Template"}
              </button>
            )}
            {canDownload && (
              <button
                type="button"
                aria-haspopup="dialog"
                disabled={!companies.data?.length || companies.isError}
                onClick={() => setImportOpen(true)}
              >
                Import Excel
              </button>
            )}
            {canDownload && (
              <button type="button" aria-haspopup="dialog" onClick={() => setHistoryBatch("")}>
                Import History
              </button>
            )}
            <Link className="primary" to="new">
              + Add employee
            </Link>
          </div>
        )}
      </header>
      {canDownload && importOpen && (
        <EmployeeImport
          key={importScope}
          initialCompany={templateCompany}
          companies={companies.data ?? []}
          onHistory={(id) => {
            setImportOpen(false);
            setHistoryBatch(id);
          }}
          onClose={() => setImportOpen(false)}
        />
      )}
      {canDownload && historyBatch !== null && (
        <EmployeeImportHistory
          key={importScope}
          scope={importScope}
          initialBatch={historyBatch}
          companies={companies.data ?? []}
          onClose={() => setHistoryBatch(null)}
        />
      )}
      {canDownload && companies.isError && (
        <p role="alert">Could not load companies. {errorMessage(companies.error)}</p>
      )}
      {canDownload && companies.isSuccess && !companies.data.length && (
        <small className="emp-template-hint" role="status">
          No companies are available for template download or import.
        </small>
      )}
      {canDownload && companies.isSuccess && companies.data.length > 1 && !filters.company && (
        <small className="emp-template-hint">Select a company below to download its Excel template.</small>
      )}
      {canDownload && download.isError && (
        <p role="alert">Template download failed. {errorMessage(download.error)}</p>
      )}
      <div className="emp-filters">
        <input
          type="search"
          aria-label="Search employees"
          placeholder="Search name, code or email"
          value={filters.q}
          onChange={(e) => change("q", e.target.value)}
        />
        {(isHr || canDownload) && select(
          "company",
          "companies",
          (companies.data ?? []).map((x) => [x.id, x.name]),
        )}
        {isHr && (
          <>
            {select(
              "branch",
              "branches",
              (branches.data ?? []).filter(match).map((x) => [x.id, x.branch_name]),
            )}
            {select(
              "department",
              "departments",
              (departments.data ?? []).filter(match).map((x) => [x.id, x.name]),
            )}
          </>
        )}
        {select(
          "status",
          "employment statuses",
          ["probation", "active", "on_notice", "resigned", "terminated"].map((x) => [
            x,
            x.replace("_", " "),
          ]),
        )}
        {select(
          "profile_status",
          "profile stages",
          ["draft", "submitted", "returned", "approved", "active"].map((x) => [x, x]),
        )}
      </div>
      {list.error ? (
        <p role="alert">{errorMessage(list.error)}</p>
      ) : !list.data ? (
        <p>Loading employees...</p>
      ) : (
        <>
          <div className="emp-scroll">
            <table>
              <thead>
                <tr>
                  {[
                    "Employee",
                    "Department",
                    "Designation",
                    "Manager",
                    "Employment",
                    "Profile",
                    "Actions",
                  ].map((x) => (
                    <th key={x}>{x}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {list.data.results.map((e) => {
                  const path = "/hrms/employees/" + e.id;
                  const profile = isHr ? path : path + "/access";
                  return (
                    <tr key={e.id}>
                      <td>
                        <Link to={profile}>{e.full_name}</Link>
                        <small>{e.employee_code}</small>
                      </td>
                      <td>{e.department_name || "-"}</td>
                      <td>{e.designation_name || "-"}</td>
                      <td>{e.manager_name || "-"}</td>
                      <td>{e.status.replace("_", " ")}</td>
                      <td>
                        <span className="emp-tag">{e.profile_status}</span>
                      </td>
                      <td>
                        <EmployeeActions name={e.full_name}>
                          {[
                            [profile, "View profile"],
                            ...(isHr
                              ? [
                                  ...(e.profile_can_edit
                                    ? [[path + "?edit=1", "Edit profile"]]
                                    : []),
                                  [path + "?section=documents", "Documents"],
                                  [path + "?section=history", "History"],
                                ]
                              : []),
                            ...(admin && e.profile_status === "active"
                              ? [[path + "/access", "Login and roles"]]
                              : []),
                          ].map(([to, title]) => (
                            <button key={title} onClick={() => go(to)}>
                              {title}
                            </button>
                          ))}
                        </EmployeeActions>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {!list.data.count && <p>No employees match these filters.</p>}
          <footer>
            <button disabled={page === 1} onClick={() => setPage(page - 1)}>
              Previous
            </button>
            Page {page}
            <button disabled={!list.data.next} onClick={() => setPage(page + 1)}>
              Next
            </button>
          </footer>
        </>
      )}
    </section>
  );
}

function EmployeeActions({ name, children }: { name: string; children: React.ReactNode }) {
  const id = useId();
  const trigger = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const box = panel.current!;
    const button = trigger.current!;
    function position() {
      const rect = button.getBoundingClientRect();
      const below = window.innerHeight - rect.bottom - 12;
      const above = rect.top - 12;
      const up = below < box.scrollHeight + 2 && above > below;
      box.style.maxHeight = Math.max(0, up ? above : below) + "px";
      box.style.top = (up ? rect.top - box.offsetHeight - 4 : rect.bottom + 4) + "px";
      box.style.left =
        Math.max(8, Math.min(rect.right, window.innerWidth - 8) - box.offsetWidth) + "px";
    }
    function closeOnScroll(event: Event) {
      if (!box.contains(event.target as Node)) box.hidePopover();
    }
    function detach() {
      window.removeEventListener("resize", position);
      document.removeEventListener("scroll", closeOnScroll, true);
    }
    function toggle() {
      if (!box.matches(":popover-open")) return detach();
      position();
      box.querySelector("button")?.focus({ preventScroll: true });
      window.addEventListener("resize", position);
      document.addEventListener("scroll", closeOnScroll, true);
    }
    box.addEventListener("toggle", toggle);
    return () => {
      detach();
      box.removeEventListener("toggle", toggle);
    };
  }, []);

  return (
    <>
      <button
        type="button"
        ref={trigger}
        aria-label={"Actions for " + name}
        aria-controls={id}
        {...{ popovertarget: id }}
      >
        •••
      </button>
      <div
        id={id}
        ref={panel}
        className="emp-options"
        {...{ popover: "auto" }}
        onClickCapture={(event) => {
          if ((event.target as Element).closest("button")) event.currentTarget.hidePopover();
        }}
        onKeyDown={(event) => {
          if (event.key === "Escape") {
            event.preventDefault();
            event.currentTarget.hidePopover();
            trigger.current?.focus();
          }
          if (event.key === "ArrowDown" || event.key === "ArrowUp") {
            event.preventDefault();
            const buttons = Array.from(event.currentTarget.querySelectorAll("button"));
            const index = buttons.indexOf(event.target as HTMLButtonElement);
            const delta = event.key === "ArrowDown" ? 1 : -1;
            buttons[(index + delta + buttons.length) % buttons.length]?.focus();
          }
        }}
      >
        {children}
      </div>
    </>
  );
}
