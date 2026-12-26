/**
 * A chart's numbers as a table behind "Show as table" (TASK-0066, TASK-0072), so every chart
 * has a non-visual equivalent. The first column is the row header.
 */
export type TableRow = { key: string; cells: string[] };

export function ChartTable({
  caption,
  columns,
  rows,
}: {
  caption: string;
  columns: string[];
  rows: TableRow[];
}) {
  if (rows.length === 0) return null;
  return (
    <details className="chart-table">
      <summary>Show as table</summary>
      <div className="chart-table-scroll" tabIndex={0} role="region" aria-label={caption}>
        <table>
          <caption className="visually-hidden">{caption}</caption>
          <thead>
            <tr>
              {columns.map((c) => (
                <th key={c} scope="col">
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.key}>
                <th scope="row">{r.cells[0]}</th>
                {r.cells.slice(1).map((c, i) => (
                  <td key={i}>{c}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
