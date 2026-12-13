import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { TokenResponse, UserSummary } from "@/types";

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  user: UserSummary | null;
  activeOrganizationId: string | null;
  setSession: (payload: TokenResponse) => void;
  setActiveOrganization: (orgId: string) => void;
  updateUserSummary: (patch: Partial<UserSummary>) => void;
  clearSession: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      accessToken: null,
      refreshToken: null,
      user: null,
      activeOrganizationId: null,
      setSession: (payload) =>
        set({
          accessToken: payload.access_token,
          refreshToken: payload.refresh_token,
          user: payload.user,
          activeOrganizationId: payload.user.organization_id,
        }),
      setActiveOrganization: (orgId) => set({ activeOrganizationId: orgId }),
      updateUserSummary: (patch) =>
        set((state) => ({
          user: state.user ? { ...state.user, ...patch } : null,
        })),
      clearSession: () =>
        set({
          accessToken: null,
          refreshToken: null,
          user: null,
          activeOrganizationId: null,
        }),
    }),
    {
      name: "nexora-auth-storage",
    }
  )
);
