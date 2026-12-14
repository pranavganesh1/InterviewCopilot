import { Developer, FullStage, Monitor, ServerRack2D } from "../authored/props";
import type { Picture } from "../shared/iso";
import { picList, picNumber, picString } from "../shared/iso";

export default function TableHall({ picture, progress }: { picture: Picture; progress: number }) {
  const pages = Math.max(2, Math.min(6, picNumber(picture, "pages", 4)));
  const active = picNumber(picture, "active", Math.floor(progress * pages));
  const rows = picList(picture, "rows", ["id", "name", "price", "stock"]);

  return (
    <FullStage
      title={picString(picture, "title", "Product search query")}
      caption={picString(picture, "caption", "SQL asks the engine; pages on disk answer.")}
      detail={picString(picture, "detail")}
    >
      <Developer x={30} y={160} />
      <Monitor
        x={150}
        y={70}
        wide={420}
        title="psql · shop"
        lines={[
          picString(picture, "sql", "SELECT * FROM products WHERE name = ?"),
          `→ page ${active}`,
          `row.${rows[active % rows.length] ?? "col"}`,
          "index probe → heap page",
        ]}
      />
      <ServerRack2D x={620} y={90} hot label="DB node" />
      <g transform="translate(760, 90)">
        {Array.from({ length: pages }, (_, index) => (
          <g key={index} transform={`translate(${(index % 2) * 150}, ${Math.floor(index / 2) * 110})`}>
            <rect
              width="130"
              height="90"
              rx="10"
              fill={index === active ? "#FACC15" : "#ffffff"}
              stroke="#166534"
              strokeWidth="3"
            />
            <text x="16" y="32" fill="#111111" fontSize="14" fontFamily="Inter, sans-serif" fontWeight="700">
              page {index}
            </text>
            <text x="16" y="58" fill="#57534E" fontSize="12" fontFamily="ui-monospace, monospace">
              8 KiB block
            </text>
          </g>
        ))}
      </g>
      <path d="M570 160 H620" stroke="#FACC15" strokeWidth="5" strokeLinecap="round" />
    </FullStage>
  );
}
