export interface ConceptInsight {
  concept_id: string;
  name: string;
  bar_depth: number;
  confidence: number;
  depth: number;
  attempts: number;
  status: string;
}

export function ConceptTable({ concepts }: { concepts: ConceptInsight[] }) {
  return (
    <table className="mt-3 w-full text-sm" data-testid="concept-table">
      <thead>
        <tr className="text-left text-xs text-stone-400">
          <th className="py-1">Concept</th>
          <th>Bar</th>
          <th>Depth</th>
          <th>Confidence</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        {concepts.map((row) => (
          <tr key={row.concept_id} className="border-t border-stone-100">
            <td className="py-1.5">{row.name}</td>
            <td>{row.bar_depth}</td>
            <td className="tabular-nums">{row.depth.toFixed(1)}</td>
            <td className="tabular-nums">{Math.round(row.confidence * 100)}%</td>
            <td>{row.status}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
