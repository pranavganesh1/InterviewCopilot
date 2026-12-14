import { useMemo } from "react";
import { renderAsset, TokenGlyph } from "./assets/catalog";
import { StoryDefs } from "./assets/primitives";
import { iso, lerpViewBox, linkPath, pointOnPath, viewBoxString, type ViewBox } from "./iso";
import type { SceneGraph, SceneLink } from "./types";

function resolveLinkPath(graph: SceneGraph, link: SceneLink): string {
  if (link.path) return link.path;
  const from = graph.entities.find((e) => e.id === link.from);
  const to = graph.entities.find((e) => e.id === link.to);
  if (!from || !to) return "M0,0 L0,0";
  return linkPath(
    [from.world.x, from.world.y, from.world.z ?? 0],
    [to.world.x, to.world.y, to.world.z ?? 0],
  );
}

export default function SceneRenderer({
  graph,
  previousCamera,
  progress = 1,
}: {
  graph: SceneGraph;
  previousCamera?: ViewBox;
  progress?: number;
}) {
  const camera = useMemo(
    () => (previousCamera ? lerpViewBox(previousCamera, graph.camera, Math.min(1, progress * 1.4)) : graph.camera),
    [graph.camera, previousCamera, progress],
  );

  const linkPaths = useMemo(() => {
    const map = new Map<string, string>();
    for (const link of graph.links) {
      map.set(link.id, resolveLinkPath(graph, link));
    }
    return map;
  }, [graph]);

  const highlight = new Set(graph.entities.filter((e) => e.state?.hot).map((e) => e.id));

  return (
    <svg
      className="stage-svg h-full w-full"
      viewBox={viewBoxString(camera)}
      role="img"
      aria-label={graph.title ?? "Lesson scene"}
      style={{ background: "transparent" }}
    >
      <StoryDefs />
      <rect
        x={camera.x}
        y={camera.y}
        width={camera.w}
        height={camera.h}
        fill="url(#story-sky)"
      />
      {graph.floor !== "none" ? (
        <g className="layer-floor" mask="url(#story-grid-mask)">
          <rect x={camera.x - 200} y={camera.y - 200} width={camera.w + 400} height={camera.h + 400} fill="url(#story-iso-grid)" />
        </g>
      ) : null}

      <g className="layer-links">
        {graph.links.map((link) => {
          const d = linkPaths.get(link.id) ?? "M0,0";
          const muted = link.style === "muted";
          const dashed = link.style === "dashed";
          return (
            <path
              key={link.id}
              className="link"
              d={d}
              fill="none"
              stroke={muted ? "#A8A29E" : "#166534"}
              strokeWidth={link.hot ? 2.2 : 1.6}
              strokeDasharray={dashed || !link.hot ? "6 5" : undefined}
              markerEnd={muted ? "url(#story-arrow-muted)" : "url(#story-arrow)"}
              opacity={muted ? 0.55 : 1}
              style={{ transition: "stroke 240ms ease, opacity 240ms ease" }}
            />
          );
        })}
      </g>

      <g className="layer-packets">
        {graph.tokens.map((token) => {
          const d = linkPaths.get(token.linkId);
          if (!d) return null;
          const pt = pointOnPath(d, token.t);
          return (
            <g key={token.id} className="pkt" transform={`translate(${pt.x} ${pt.y})`}>
              <TokenGlyph art={token.art ?? "packet"} hot={token.hot} />
            </g>
          );
        })}
      </g>

      <g className="layer-ents">
        {graph.entities.map((ent) => {
          const screen = iso(ent.world.x, ent.world.y, ent.world.z ?? 0);
          const hot = Boolean(ent.state?.hot) || highlight.has(ent.id);
          const dim = Boolean(ent.state?.dim);
          return (
            <g
              key={ent.id}
              className={`ent ent--${ent.kind}`}
              transform={`translate(${screen.x} ${screen.y})`}
              opacity={dim ? 0.35 : 1}
              style={{ transition: "opacity 280ms ease" }}
            >
              {renderAsset(ent.asset, ent.state ?? {}, hot, ent.scale ?? 1)}
            </g>
          );
        })}
      </g>

      <g className="layer-over">
        {graph.labels.map((label) => {
          const ent = graph.entities.find((e) => e.id === label.anchorId);
          if (!ent) return null;
          const screen = iso(ent.world.x, ent.world.y, (ent.world.z ?? 0) + 1.2);
          const ox = label.offset?.x ?? 0;
          const oy = label.offset?.y ?? -70;
          const width = Math.max(48, label.text.length * 7 + 16);
          return (
            <g key={label.id} transform={`translate(${screen.x + ox} ${screen.y + oy})`}>
              <rect x={-width / 2} y="-11" width={width} height="20" rx="10" fill="#FFFFFF" stroke="#166534" strokeWidth="1.3" />
              <text
                textAnchor="middle"
                y="4"
                fill="#111111"
                fontSize="11"
                fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
                fontWeight="700"
              >
                {label.text}
              </text>
            </g>
          );
        })}
      </g>
    </svg>
  );
}
