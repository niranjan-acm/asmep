import { useId, useRef } from "react";
export function ActionMenu({
  name,
  items,
}: {
  name: string;
  items: { label: string; run: () => void }[];
}) {
  const trigger = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const id = useId();
  function toggle() {
    const button = trigger.current!,
      box = panel.current!;
    if (!box.matches(":popover-open")) return;
    const rect = button.getBoundingClientRect();
    box.style.left = Math.max(8, rect.right - box.offsetWidth) + "px";
    box.style.top =
      Math.max(8, Math.min(innerHeight - box.offsetHeight - 8, rect.bottom + 4)) + "px";
    box.querySelector("button")?.focus();
  }
  return (
    <>
      <button
        type="button"
        className="dots"
        ref={trigger}
        aria-controls={id}
        aria-label={"Actions for " + name}
        {...{ popovertarget: id }}
        onClick={() => requestAnimationFrame(toggle)}
      >
        ⋮
      </button>
      <div
        className="action-popover"
        {...{ popover: "auto" }}
        id={id}
        ref={panel}
        onKeyDown={(e) => {
          if (e.key === "Escape") {
            panel.current?.hidePopover();
            trigger.current?.focus();
          }
          if (["ArrowDown", "ArrowUp"].includes(e.key)) {
            e.preventDefault();
            const nodes = Array.from(e.currentTarget.querySelectorAll("button"));
            nodes[
              (nodes.indexOf(document.activeElement as HTMLButtonElement) +
                (e.key === "ArrowDown" ? 1 : -1) +
                nodes.length) %
                nodes.length
            ]?.focus();
          }
        }}
      >
        {items.map((item) => (
          <button
            type="button"
            key={item.label}
            onClick={() => {
              panel.current?.hidePopover();
              trigger.current?.focus();
              item.run();
            }}
          >
            {item.label}
          </button>
        ))}
      </div>
    </>
  );
}
