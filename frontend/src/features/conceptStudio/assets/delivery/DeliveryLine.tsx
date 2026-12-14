import { Developer, FullStage, Laptop, Monitor, ServerRack2D } from "../authored/props";
import type { Picture } from "../shared/iso";
import { picList, picNumber, picString } from "../shared/iso";

export default function DeliveryLine({ picture, progress }: { picture: Picture; progress: number }) {
  const stages = picList(picture, "stages", ["Edit", "Review", "CI", "Test", "Deploy"]);
  const active = picNumber(picture, "active", Math.floor(progress * stages.length));

  return (
    <FullStage
      title={picString(picture, "title", "Shipping a change")}
      caption={picString(picture, "caption", "Code moves through review, CI, tests, then production.")}
      detail={picString(picture, "detail")}
    >
      <Developer x={30} y={160} />
      <Laptop x={140} y={260} open={active === 0 ? 1 : 0.85} />
      <Monitor
        x={360}
        y={70}
        wide={300}
        title="git · pull/42"
        lines={[`stage: ${stages[active]}`, "+42 −3", "checks running", active >= 4 ? "live" : "pending"]}
      />
      <g transform="translate(120, 380)">
        {stages.map((stage, index) => {
          const done = index < active;
          const hot = index === active;
          return (
            <g key={stage} transform={`translate(${index * 180}, 0)`}>
              <rect
                width="150"
                height="90"
                rx="14"
                fill={hot ? "#FACC15" : done ? "#166534" : "#ffffff"}
                stroke="#111111"
                strokeWidth="3"
              />
              <text
                x="75"
                y="52"
                textAnchor="middle"
                fill={done && !hot ? "#ffffff" : "#111111"}
                fontSize="18"
                fontFamily="Inter, sans-serif"
                fontWeight="700"
              >
                {stage}
              </text>
              {index < stages.length - 1 && (
                <path d="M150 45 H180" stroke="#166534" strokeWidth="4" />
              )}
            </g>
          );
        })}
      </g>
      <ServerRack2D x={900} y={90} hot={active >= stages.length - 1} label="prod" />
    </FullStage>
  );
}
