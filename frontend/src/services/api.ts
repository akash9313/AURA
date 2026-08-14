import { useAuraStore } from '../store/useAuraStore';

const AURA_API_BASE = 'http://localhost:8000';
const AURA_WS_URL  = 'ws://localhost:8000/ws/chat';

export class AuraAPIService {
  private static instance: AuraAPIService;
  private ws: WebSocket | null = null;
  private wsReady: boolean = false;
  private pendingResolvers: Array<(data: any) => void> = [];

  public static getInstance(): AuraAPIService {
    if (!AuraAPIService.instance) {
      AuraAPIService.instance = new AuraAPIService();
    }
    return AuraAPIService.instance;
  }

  // ─── WebSocket lifecycle ──────────────────────────────────────────────────

  private connectWebSocket(): Promise<void> {
    return new Promise((resolve) => {
      if (this.ws && this.wsReady) {
        resolve();
        return;
      }

      try {
        this.ws = new WebSocket(AURA_WS_URL);

        this.ws.onopen = () => {
          this.wsReady = true;
          resolve();
        };

        this.ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            const store = useAuraStore.getState();

            if (data.type === 'thinking') {
              // Optionally show a typing indicator — store can surface this
              store.addDevLog('THINKING', { session: data.session_id });

            } else if (data.type === 'reply') {
              store.addMessage({ role: 'assistant', content: data.content });
              if (data.workflow) store.setWorkflow(data.workflow);
              store.addDevLog('WORKFLOW_COMPLETED', { response: data.content });

              // Resolve any waiting promises
              const resolver = this.pendingResolvers.shift();
              if (resolver) resolver(data);
            }
          } catch {
            // ignore malformed frames
          }
        };

        this.ws.onerror = () => {
          this.wsReady = false;
          resolve(); // don't reject — fallback to HTTP
        };

        this.ws.onclose = () => {
          this.wsReady = false;
          this.ws = null;
        };

      } catch {
        this.wsReady = false;
        resolve();
      }
    });
  }

  // ─── HTTP fallback ────────────────────────────────────────────────────────

  private async sendViaHTTP(prompt: string): Promise<void> {
    const store = useAuraStore.getState();
    try {
      const res = await fetch(`${AURA_API_BASE}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: prompt, session_id: 'default' }),
      });
      const data = await res.json();
      store.addMessage({ role: 'assistant', content: data.reply });
      if (data.workflow) store.setWorkflow(data.workflow);
      store.addDevLog('WORKFLOW_COMPLETED', { response: data.reply });
    } catch (err) {
      store.addMessage({
        role: 'assistant',
        content: '⚠️ Could not reach the AURA backend. Make sure it is running on port 8000.',
      });
    }
  }

  // ─── Public API ───────────────────────────────────────────────────────────

  public async sendMessage(prompt: string): Promise<void> {
    const store = useAuraStore.getState();
    store.addMessage({ role: 'user', content: prompt });
    store.addDevLog('GOAL_CREATED', { goal: prompt });

    // Prefer WebSocket for real-time streaming
    await this.connectWebSocket();

    if (this.ws && this.wsReady) {
      this.ws.send(JSON.stringify({ message: prompt, session_id: 'default' }));
    } else {
      // Fall back to HTTP POST
      await this.sendViaHTTP(prompt);
    }
  }

  // ─── Status check ─────────────────────────────────────────────────────────

  public async getStatus(): Promise<{ online: boolean; services: Record<string, string> }> {
    try {
      const res = await fetch(`${AURA_API_BASE}/api/status`);
      const data = await res.json();
      return { online: data.status === 'online', services: data.services };
    } catch {
      return { online: false, services: {} };
    }
  }

  public async getCapabilities(): Promise<string[]> {
    try {
      const res = await fetch(`${AURA_API_BASE}/api/capabilities`);
      const data = await res.json();
      return data.capabilities ?? [];
    } catch {
      return [];
    }
  }
}

export const auraAPI = AuraAPIService.getInstance();

