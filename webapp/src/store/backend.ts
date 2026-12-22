import { create } from "zustand";
import { api, type CraftApp } from "../lib/api";

interface BackendState {
	health: {
		status: string;
		apps: number;
		installed: number;
		version?: string;
	} | null;
	status: "connecting" | "loading" | "ready" | "down";
	apps: CraftApp[];
	missing: string[];
	refresh: () => Promise<void>;
}

export const useBackend = create<BackendState>((set) => ({
	health: null,
	status: "connecting",
	apps: [],
	missing: [],
	refresh: async () => {
		// Exponential backoff: 1s, 2s, 4s, 8s - backend may still be booting.
		for (const wait of [0, 1000, 2000, 4000, 8000]) {
			if (wait) await new Promise((r) => setTimeout(r, wait));
			try {
				const health = await api<{
					status: string;
					apps: number;
					installed: number;
					version?: string;
				}>("/api/health");
				// Health answers at once; the app list waits for every CLI's version.
				set((s) => ({
					health,
					status: s.apps.length ? "ready" : "loading",
				}));
				const crafts = await api<{ apps: CraftApp[] }>("/api/crafts");
				set({
					status: "ready",
					apps: crafts.apps,
					missing: crafts.apps.filter((a) => !a.installed).map((a) => a.name),
				});
				return;
			} catch {
				/* retry on the backoff schedule */
			}
		}
		set({ health: null, status: "down" });
	},
}));
