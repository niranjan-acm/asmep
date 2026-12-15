import type { ButtonHTMLAttributes } from "react";

export function Button(props: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      {...props}
      style={{ padding: "8px 14px", borderRadius: 6, border: "1px solid #33338F", ...props.style }}
    />
  );
}
