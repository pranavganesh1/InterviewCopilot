import { useEffect, useRef } from "react";
import { useLocation } from "react-router-dom";
import ModelOrderEditor from "./ModelOrderEditor";
import ProviderCards from "./ProviderCards";
import { useProviderCredentials } from "./useProviderCredentials";

export default function ByokSection() {
  const { featureDisabled } = useProviderCredentials("me");
  const { hash } = useLocation();
  const ref = useRef<HTMLElement>(null);
  // In-app links to /profile#ai-providers: the router does not scroll to hashes itself.
  useEffect(() => {
    if (hash === "#ai-providers") ref.current?.scrollIntoView({ block: "start" });
  }, [hash, featureDisabled]);
  if (featureDisabled) return null;

  return (
    <section
      ref={ref}
      id="ai-providers"
      data-testid="byok-section"
      className="scroll-mt-24 space-y-3"
    >
      <div>
        <h2 className="text-sm font-semibold text-ink">Bring your own key (BYOK)</h2>
        <p className="mt-1 text-xs text-ink-soft">
          Your key overrides the admin default for your requests. Keys are stored
          encrypted and are never shown again after saving — only a short hint.
        </p>
      </div>
      <ProviderCards scope="me" />
      <ModelOrderEditor scope="me" />
    </section>
  );
}
