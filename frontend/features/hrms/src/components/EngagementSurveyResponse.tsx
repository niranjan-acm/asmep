import { Field, Select, Textarea } from "@platform/ui";
import type { Question } from "../schemas/engagement";

export function EngagementSurveyResponse({ questions, values, update }: {
  questions: Question[]; values: Record<string, string>; update: (id: string, value: string) => void;
}) {
  return <div style={{ display: "grid", gap: 16, gridColumn: "1 / -1" }}>
    {questions.map(q => {
      const value = values[q.id] ?? "";
      const options = q.kind === "rating" ? ["1","2","3","4","5"] : q.kind === "yes_no" ? ["Yes","No"] : q.options;
      return <Field label={q.title} key={q.id}>
        {q.kind === "text" ? <Textarea required maxLength={2000} value={value} onChange={e => update(q.id,e.target.value)} /> :
          <Select required multiple={q.kind === "multiple"} value={q.kind === "multiple" ? value.split("|") : value}
            onChange={e => update(q.id, Array.from(e.target.selectedOptions, o => o.value).join("|"))}>
            {q.kind !== "multiple" && <option value="">Select...</option>}
            {options.map(option => <option key={option} value={option}>{option}</option>)}
          </Select>}
      </Field>;
    })}
  </div>;
}
