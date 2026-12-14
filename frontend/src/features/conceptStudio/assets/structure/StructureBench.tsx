import { Developer, FullStage, Laptop, Monitor } from "../authored/props";
import type { Picture } from "../shared/iso";
import { picList, picNumber, picString } from "../shared/iso";

export default function StructureBench({ picture, progress }: { picture: Picture; progress: number }) {
  const cells = picList(picture, "cells", ["Ann", "Ben", "Cara", "Drew", "Eve", "Fay"]);
  const cursor = picNumber(picture, "cursor", Math.floor(progress * Math.max(1, cells.length - 1)));
  const kind = picString(picture, "kind", "array");

  return (
    <FullStage
      title={picString(picture, "title", "Contacts list")}
      caption={picString(picture, "caption", "A real app walks contiguous slots — that is an array.")}
      detail={picString(picture, "detail", `${kind} · index ${cursor}`)}
    >
      <Developer x={40} y={180} />
      <Laptop x={140} y={280} />
      <Monitor
        x={360}
        y={80}
        wide={320}
        title="contacts.app"
        lines={[`scan ${kind}`, `index = ${cursor}`, cells[cursor] ?? "—", "O(1) slot access"]}
      />
      <g transform="translate(120, 380)">
        {cells.map((cell, index) => {
          const active = index === cursor;
          return (
            <g key={`${cell}-${index}`} transform={`translate(${index * 145}, 0)`}>
              <rect
                width="130"
                height="110"
                rx="12"
                fill={active ? "#FACC15" : "#ffffff"}
                stroke="#166534"
                strokeWidth="3"
              />
              <text x="16" y="28" fill="#78716C" fontSize="12" fontFamily="ui-monospace, monospace">
                [{index}]
              </text>
              <text x="65" y="68" textAnchor="middle" fill="#111111" fontSize="22" fontFamily="Inter, sans-serif" fontWeight="700">
                {cell}
              </text>
              {kind === "list" && index < cells.length - 1 && (
                <text x="138" y="60" fill="#166534" fontSize="22" fontFamily="Inter, sans-serif" fontWeight="700">
                  →
                </text>
              )}
            </g>
          );
        })}
      </g>
    </FullStage>
  );
}
