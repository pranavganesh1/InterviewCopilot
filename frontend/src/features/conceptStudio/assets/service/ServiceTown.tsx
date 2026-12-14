import { Developer, FullStage, Monitor, Phone, ServerRack2D } from "../authored/props";
import type { Picture } from "../shared/iso";
import { picList, picNumber, picString } from "../shared/iso";

export default function ServiceTown({ picture, progress }: { picture: Picture; progress: number }) {
  const nodes = picList(picture, "nodes", ["Client", "API", "Cache", "DB", "Worker"]);
  const active = picNumber(picture, "active", Math.floor(progress * nodes.length));

  return (
    <FullStage
      title={picString(picture, "title", "A product request path")}
      caption={picString(picture, "caption", "Users hit an API that fans out across services.")}
      detail={picString(picture, "detail")}
    >
      <Phone x={40} y={200} label="user" />
      <Developer x={120} y={160} />
      <Monitor
        x={240}
        y={60}
        wide={260}
        title="mobile app"
        lines={["POST /orders", nodes[active] ?? "…", "trace-id ab12"]}
      />
      {nodes.map((node, index) => (
        <g key={node} transform={`translate(${540 + (index % 3) * 170}, ${80 + Math.floor(index / 3) * 200})`}>
          {index >= 3 ? (
            <ServerRack2D x={0} y={0} hot={index === active} label={node} />
          ) : (
            <>
              <rect
                width="150"
                height="120"
                rx="14"
                fill={index === active ? "#FACC15" : "#ffffff"}
                stroke="#166534"
                strokeWidth="3"
              />
              <text x="75" y="68" textAnchor="middle" fill="#111111" fontSize="18" fontFamily="Inter, sans-serif" fontWeight="700">
                {node}
              </text>
            </>
          )}
        </g>
      ))}
      <path
        d="M500 140 H540 M690 140 H710 M860 140 H880 M620 200 V280"
        fill="none"
        stroke="#166534"
        strokeWidth="4"
        strokeDasharray="8 6"
      />
    </FullStage>
  );
}
