import { Field, Select, Textarea } from "@platform/ui";
import type { Question } from "../schemas/exitManagement";

type Props = { questions: Question[]; values: Record<string,string>; update: (id: string, value: string) => void };

export function ExitInterviewForm({ questions, values, update }: Props) {
  return <>{questions.map(q => {
    const value = values[q.id] ?? "";
    const options = q.kind === "rating" ? ["1","2","3","4","5"] : q.kind === "yes_no" ? ["Yes","No"] : q.options;
    const multiple = q.kind === "multiple";
    return <Field key={q.id} label={q.title}>
      {q.kind === "text" ? <Textarea required value={value} maxLength={2000} onChange={e => update(q.id,e.target.value)} />
        : <Select required multiple={multiple} value={multiple ? value.split("|") : value}
          onChange={e => update(q.id,Array.from(e.target.selectedOptions,o => o.value).join("|"))}>
          {!multiple && <option value="">Select...</option>}
          {options.map(v => <option key={v} value={v}>{v}</option>)}
        </Select>}
    </Field>;
  })}</>;
}
