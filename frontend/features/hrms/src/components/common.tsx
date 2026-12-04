import { errorMessage } from "@platform/api-client";
import { useAuth } from "@platform/auth";
import { Notice } from "@platform/ui";
import type { ReactNode } from "react";

export function useAccess() {
  const { me } = useAuth();
  return {
    me,
    employee: me?.employee ?? null,
    isHr: !!me?.permissions.manage_hr,
    isApprover: !!me?.permissions.approve_team_requests,
  };
}

export const ErrorNote = ({ error }: { error: unknown }) => (error ? <Notice tone="bad">{errorMessage(error)}</Notice> : null);

export function NeedsProfile({ children }: { children: ReactNode }) {
  const { employee } = useAccess();
  if (!employee) return <Notice tone="warn">Your login is not linked to an employee profile, so there is nothing to show here. Ask HR to link it.</Notice>;
  return <>{children}</>;
}

export function RequireHr({ children }: { children: ReactNode }) {
  const { isHr } = useAccess();
  return isHr ? <>{children}</> : <Notice tone="warn">Only HR and Admin can open this page.</Notice>;
}

export function RequireApprover({ children }: { children: ReactNode }) {
  const { isApprover } = useAccess();
  return isApprover ? <>{children}</> : <Notice tone="warn">Only managers and HR can open this page.</Notice>;
}
