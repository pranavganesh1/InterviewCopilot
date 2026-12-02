import ProviderCards from "./ProviderCards";
import { useProviderCredentials } from "./useProviderCredentials";

export default function ByokSection() {
  const { featureDisabled } = useProviderCredentials("me");
  if (featureDisabled) return null;

  return (
    <section id="api-keys" data-testid="byok-section" className="space-y-3">
      <div>
        <h2 className="text-sm font-semibold text-stone-800">
          Bring your own key (BYOK)
        </h2>
        <p className="mt-1 text-xs text-stone-500">
          Your key overrides the admin default for your requests. Keys are stored
          encrypted and are never shown again after saving — only a short hint.
        </p>
      </div>
      <ProviderCards scope="me" />
    </section>
  );
}
