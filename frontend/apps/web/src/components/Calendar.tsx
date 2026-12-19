import { useState } from "react";
import { UI } from "../config/modules.config";

export function Calendar() {
  const [today] = useState(() => new Date());
  const [date, setDate] = useState(today);
  const year = date.getFullYear();
  const month = date.getMonth();
  const first = new Date(year, month, 1).getDay();
  function move(offset: number) {
    setDate(new Date(year, month + offset, 1));
  }
  return (
    <section className="card" aria-labelledby="ct">
      <div className="ch">
        <div className="btns">
          <button id="prev" aria-label={UI.previous} onClick={() => move(-1)}>
            &lsaquo;
          </button>
          <button id="next" aria-label={UI.next} onClick={() => move(1)}>
            &rsaquo;
          </button>
          <button id="tod" onClick={() => setDate(today)}>
            {UI.today}
          </button>
        </div>
        <h2 id="ct">{`${UI.months[month]} ${year}`}</h2>
        <div className="btns">
          {UI.views.map((view, i) => (
            <button key={view} className={i === 0 ? "on" : undefined}>
              {view}
            </button>
          ))}
        </div>
      </div>
      <div className="cal" id="cal">
        {UI.weekdays.map((day) => (
          <div className="dow" key={day}>
            {day}
          </div>
        ))}
        {Array.from({ length: 42 }, (_, index) => {
          const cell = new Date(year, month, index - first + 1);
          const outside = cell.getMonth() !== month;
          const current = cell.toDateString() === today.toDateString();
          return (
            <div key={index} className={outside ? "day out" : current ? "day today" : "day"}>
              {cell.getDate()}
            </div>
          );
        })}
      </div>
    </section>
  );
}
