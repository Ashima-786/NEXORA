import { create } from "zustand";

export interface LiveEvent {
  id: string;
  type: string;
  message: string;
  timestamp: string;
}

interface UIState {
  sidebarCollapsed: boolean;
  rightPanelOpen: boolean;
  commandPaletteOpen: boolean;
  wsConnected: boolean;
  globalSearchQuery: string;
  liveEvents: LiveEvent[];
  toggleSidebar: () => void;
  setRightPanelOpen: (open: boolean) => void;
  setCommandPaletteOpen: (open: boolean) => void;
  setWsConnected: (connected: boolean) => void;
  setGlobalSearchQuery: (q: string) => void;
  pushLiveEvent: (evt: Omit<LiveEvent, "id">) => void;
}

export const useUIStore = create<UIState>((set) => ({
  sidebarCollapsed: false,
  rightPanelOpen: true,
  commandPaletteOpen: false,
  wsConnected: false,
  globalSearchQuery: "",
  liveEvents: [],
  toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
  setRightPanelOpen: (open) => set({ rightPanelOpen: open }),
  setCommandPaletteOpen: (open) => set({ commandPaletteOpen: open }),
  setWsConnected: (connected) => set({ wsConnected: connected }),
  setGlobalSearchQuery: (q) => set({ globalSearchQuery: q }),
  pushLiveEvent: (evt) =>
    set((s) => ({
      liveEvents: [
        { ...evt, id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}` },
        ...s.liveEvents,
      ].slice(0, 20),
    })),
}));
