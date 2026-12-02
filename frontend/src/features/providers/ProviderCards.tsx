import { PROVIDERS } from "../../lib/api/providers";
import { credentialByProvider } from "./helpers";
import ProviderCard from "./ProviderCard";
import { useProviderCredentials, type ProviderScope } from "./useProviderCredentials";

export default function ProviderCards({ scope }: { scope: ProviderScope }) {
  const { list, queryKey, featureDisabled } = useProviderCredentials(scope);

  // Feature flag off => backend 404: hide the whole surface cleanly.
  if (featureDisabled) return null;
  if (list.isLoading) return <p className="text-sm text-stone-500">Loading providers…</p>;
  if (list.isError)
    return (
      <p role="alert" className="text-sm text-red-600">
        Could not load provider settings.
      </p>
    );

  const credentials = list.data?.credentials ?? [];
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {PROVIDERS.map((provider) => {
        const credential = credentialByProvider(credentials, provider.id);
        return (
          <ProviderCard
            key={`${provider.id}:${credential?.updated_at ?? "none"}`}
            scope={scope}
            provider={provider}
            credential={credential}
            queryKey={queryKey}
          />
        );
      })}
    </div>
  );
}
