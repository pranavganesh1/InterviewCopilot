import ModelOrderEditor from "../providers/ModelOrderEditor";
import ProviderCards from "../providers/ProviderCards";
import { useProviderCredentials } from "../providers/useProviderCredentials";
import FreeOnboardingSwitch from "./FreeOnboardingSwitch";
import WebSearchSettingsCard from "./WebSearchSettingsCard";

export default function AdminProvidersPage() {
  const { featureDisabled } = useProviderCredentials("admin");
  if (featureDisabled) return null;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold">Admin · Providers</h1>
        <p className="mt-1 text-sm text-ink-soft">
          Global model-provider credentials. Keys are stored encrypted and never
          displayed after saving. A user&apos;s own key takes precedence over these
          defaults.
        </p>
      </div>
      <FreeOnboardingSwitch />
      <ProviderCards scope="admin" />
      <ModelOrderEditor scope="admin" />
      <WebSearchSettingsCard />
    </div>
  );
}
