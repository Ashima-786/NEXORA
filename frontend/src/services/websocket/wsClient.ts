import type { QueryClient } from "@tanstack/react-query";
import { useAuthStore } from "@/store/authStore";
import { useUIStore } from "@/store/uiStore";

class NexoraWebSocketClient {
  private ws: WebSocket | null = null;
  private reconnectTimer: number | null = null;
  private manualClose = false;
  private queryClient: QueryClient | null = null;

  setQueryClient(qc: QueryClient) {
    this.queryClient = qc;
  }

  connect() {
    const token = useAuthStore.getState().accessToken;
    if (!token) return;
    if (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)) {
      return;
    }

    this.manualClose = false;
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    const explicitWs = import.meta.env.VITE_WS_URL;
    const explicitApi = import.meta.env.VITE_API_BASE_URL;
    let wsBase = `${protocol}://${window.location.host}`;
    if (explicitWs) {
      wsBase = explicitWs.replace(/\/$/, "");
    } else if (explicitApi && /^https?:\/\//i.test(explicitApi)) {
      const parsed = new URL(explicitApi);
      wsBase = `${parsed.protocol === "https:" ? "wss" : "ws"}://${parsed.host}`;
    }
    const wsUrl = `${wsBase}/ws?token=${encodeURIComponent(token)}`;
    const socket = new WebSocket(wsUrl);

    socket.onopen = () => {
      useUIStore.getState().setWsConnected(true);
    };

    socket.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.type === "task_progress") {
          useUIStore.getState().pushLiveEvent({
            type: msg.type,
            message: `[${msg.payload?.stage || "TASK"}] ${msg.payload?.message || "Updated"}`,
            timestamp: msg.timestamp || new Date().toISOString(),
          });
          this.queryClient?.invalidateQueries({ queryKey: ["tasks"] });
          this.queryClient?.invalidateQueries({ queryKey: ["dashboard-overview"] });
        } else if (msg.type === "notification") {
          useUIStore.getState().pushLiveEvent({
            type: msg.type,
            message: `${msg.payload?.title || "Notification"}`,
            timestamp: msg.timestamp || new Date().toISOString(),
          });
          this.queryClient?.invalidateQueries({ queryKey: ["notifications"] });
        } else if (msg.type === "simulation_completed") {
          useUIStore.getState().pushLiveEvent({
            type: msg.type,
            message: `Simulation ready: ${msg.payload?.title || "Completed"}`,
            timestamp: msg.timestamp || new Date().toISOString(),
          });
          this.queryClient?.invalidateQueries({ queryKey: ["simulations"] });
        } else if (msg.type === "workflow_execution") {
          useUIStore.getState().pushLiveEvent({
            type: msg.type,
            message: `Workflow status: ${msg.payload?.status || "updated"}`,
            timestamp: msg.timestamp || new Date().toISOString(),
          });
          this.queryClient?.invalidateQueries({ queryKey: ["workflows"] });
        }
      } catch {
        // Ignore malformed frames
      }
    };

    socket.onclose = () => {
      useUIStore.getState().setWsConnected(false);
      this.ws = null;
      if (!this.manualClose && useAuthStore.getState().accessToken) {
        this.reconnectTimer = window.setTimeout(() => this.connect(), 5000);
      }
    };

    this.ws = socket;
  }

  disconnect() {
    this.manualClose = true;
    if (this.reconnectTimer) {
      window.clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    useUIStore.getState().setWsConnected(false);
  }
}

export const wsClient = new NexoraWebSocketClient();
