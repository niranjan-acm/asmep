import { useRef, useState, type InputHTMLAttributes } from "react";

export function localDay(date = new Date()) {
  const pad = (n: number) => String(n).padStart(2, "0");
  return [date.getFullYear(), pad(date.getMonth() + 1), pad(date.getDate())].join("-");
}

export function displayDate(value: string) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
  return match ? match[3] + "-" + match[2] + "-" + match[1] : value;
}

export function displayTimestamp(value: string) {
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) return displayDate(value);
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  const day = displayDate(localDay(date));
  return day + " " + date.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
}

type Props = InputHTMLAttributes<HTMLInputElement>;

export function DateControl(props: Props) {
  if (props.type !== "date" && props.type !== "datetime-local") return <input {...props} />;
  return <DateEntry {...props} />;
}

function DateEntry({ value, defaultValue, onChange, type, ...props }: Props) {
  const picker = useRef<HTMLInputElement>(null);
  const [local, setLocal] = useState(String(defaultValue ?? ""));
  const iso = String(value ?? local);
  const timed = type === "datetime-local";
  const [day, time] = iso.split("T");
  const formatted = displayDate(day) + (time ? " " + time.slice(0, 5) : "");
  const [draft, setDraft] = useState<string | null>(null);
  const text = useRef<HTMLInputElement>(null);
  const hint = timed ? "DD-MM-YYYY HH:mm" : "DD-MM-YYYY";

  return (
    <span className="date-entry">
      <input
        ref={text}
        id={props.id}
        aria-label={props["aria-label"]}
        className={props.className}
        disabled={props.disabled}
        readOnly={props.readOnly}
        required={props.required}
        aria-describedby={props["aria-describedby"]}
        placeholder={hint}
        value={draft ?? formatted}
        autoComplete="off"
        onChange={(e) => {
          const input = e.currentTarget;
          const raw = input.value;
          const match = /^(\d{2})-(\d{2})-(\d{4})(?: (\d{2}:\d{2}))?$/.exec(raw);
          const native = picker.current!;
          const next = match && Boolean(match[4]) === timed
            ? match[3] + "-" + match[2] + "-" + match[1] + (timed ? "T" + match[4] : "")
            : "";
          const probe = document.createElement("input");
          probe.type = type!;
          probe.value = next;
          probe.min = native.min;
          probe.max = native.max;
          const valid = !raw || (next && probe.value === next && probe.validity.valid);
          const error = probe.validity.rangeOverflow
            ? "Enter a date on or before " + displayDate(native.max) + "."
            : probe.validity.rangeUnderflow
              ? "Enter a date on or after " + displayDate(native.min) + "."
              : "Enter a valid date in " + hint + " format.";
          input.setCustomValidity(valid ? "" : error);
          setDraft(valid ? null : raw);
          const submission = valid ? next : "";
          if (native.value !== submission) {
            // Keep the original ISO form control and React change handlers in sync.
            Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")!.set!.call(native, submission);
            native.dispatchEvent(new Event("change", { bubbles: true }));
          }
        }}
      />
      <input
        {...props}
        id={undefined}
        aria-label="Open calendar"
        className="date-picker"
        ref={picker}
        type={type}
        value={iso}
        onChange={(e) => {
          if (e.nativeEvent.isTrusted) {
            text.current?.setCustomValidity("");
            setDraft(null);
          }
          setLocal(e.currentTarget.value);
          onChange?.(e);
        }}
      />
    </span>
  );
}
