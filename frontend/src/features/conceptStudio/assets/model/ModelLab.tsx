import { Developer, FullStage, Monitor, Phone } from "../authored/props";
import type { Picture } from "../shared/iso";
import { picNumber, picString } from "../shared/iso";

export default function ModelLab({ picture, progress }: { picture: Picture; progress: number }) {
  const loss = picNumber(picture, "loss", Math.max(0.05, 1 - progress));
  const pred = picString(picture, "pred", "cat");
  const layer = Math.min(2, Math.floor(progress * 3));
  const layers = ["input", "hidden", "output"];

  return (
    <FullStage
      title={picString(picture, "title", "Classifying a photo")}
      caption={picString(picture, "caption", "Pixels become activations; loss updates weights.")}
      detail={picString(picture, "detail", `loss ${loss.toFixed(2)} · pred ${pred}`)}
    >
      <Developer x={20} y={180} />
      <Phone x={140} y={220} label="camera" />
      <Monitor
        x={230}
        y={70}
        wide={280}
        title="sample.png"
        lines={["RGB tensor", `label → ${pred}`, `loss ${loss.toFixed(2)}`, "batch 1"]}
      />
      <g transform="translate(560, 90)">
        {layers.map((name, index) => (
          <g key={name} transform={`translate(${index * 160}, 0)`}>
            <rect
              width="130"
              height="220"
              rx="14"
              fill={index === layer ? "#FACC15" : "#ffffff"}
              stroke="#166534"
              strokeWidth="3"
            />
            <text x="65" y="36" textAnchor="middle" fill="#111111" fontSize="16" fontFamily="Inter, sans-serif" fontWeight="700">
              {name}
            </text>
            {Array.from({ length: 5 }, (_, n) => (
              <circle
                key={n}
                cx="65"
                cy={70 + n * 28}
                r="10"
                fill={index === layer ? "#166534" : "#BBF7D0"}
                stroke="#111111"
              />
            ))}
            {index < 2 && (
              <path d="M130 110 H160" stroke="#166534" strokeWidth="3" markerEnd="url(#arrow)" />
            )}
          </g>
        ))}
      </g>
      <rect x="560" y="360" width="420" height="18" rx="9" fill="#E7E5E4" />
      <rect x="560" y="360" width={420 * Math.min(1, 1 - loss)} height="18" rx="9" fill="#166534" />
      <text x="560" y="400" fill="#111111" fontSize="14" fontFamily="Inter, sans-serif">
        training progress (1 − loss)
      </text>
    </FullStage>
  );
}
