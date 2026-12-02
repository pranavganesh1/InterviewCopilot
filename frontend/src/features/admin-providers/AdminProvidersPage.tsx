import ProviderCards from "../providers/ProviderCards";
import { useProviderCredentials } from "../providers/useProviderCredentials";
import WebSearchSettingsCard from "./WebSearchSettingsCard";

export default function AdminProvidersPage() {
  const { featureDisabled } = useProviderCredentials("admin");
  if (featureDisabled) return null;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold">Admin · Providers</h1>
        <p className="mt-1 text-sm text-stone-500">
          Global model-provider credentials. Keys are stored encrypted and never
          displayed after saving. A user&apos;s own key takes precedence over these
          defaults.
        </p>
      </div>
      <ProviderCards scope="admin" />
      <WebSearchSettingsCard />
    </div>
  );
}
