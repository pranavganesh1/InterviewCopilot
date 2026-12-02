import { useQuery } from "@tanstack/react-query";
import { listAdminProviders, listMyProviders } from "../../lib/api/providers";
import { isProviderFeatureDisabled } from "./helpers";

export type ProviderScope = "admin" | "me";
export type ProviderQueryKey =
  | readonly ["admin-providers"]
  | readonly ["my-providers"];

export function providerQueryKey(scope: ProviderScope): ProviderQueryKey {
  return scope === "admin" ? ["admin-providers"] : ["my-providers"];
}

/** Shared list query. A feature-flag 404 is converted to `featureDisabled`. */
export function useProviderCredentials(scope: ProviderScope) {
  const queryKey = providerQueryKey(scope);
  const list = useQuery({
    queryKey,
    queryFn: () => (scope === "admin" ? listAdminProviders() : listMyProviders()),
    retry: false,
  });
  return {
    list,
    queryKey,
    featureDisabled: isProviderFeatureDisabled(list.error),
  };
}
