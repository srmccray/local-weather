import { tonightLines, type Tonight } from "./tonight";

/** Aurora and stargazing at the top of the Sky card (TASK-0125); nothing when quiet. */
export function TonightLines({ tonight }: { tonight: Tonight | undefined }) {
  const lines = tonightLines(tonight);
  if (lines.length === 0) return null;
  return (
    <ul className="sky-tonight" aria-label="Tonight's sky">
      {lines.map((line) => (
        <li key={line.key} className={`sky-tonight-${line.key}`}>
          {line.text}
        </li>
      ))}
    </ul>
  );
}
