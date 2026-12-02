export function StreamingText({ text }: { text: string }) {
  if (!text) return null;
  return (
    <p className="text-sm text-stone-700" data-testid="streaming-text">
      {text}
    </p>
  );
}
