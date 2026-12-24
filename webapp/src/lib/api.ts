declare global {
	interface Window {
		__TAURI__?: unknown;
		__TAURI_INTERNALS__?: unknown;
	}
}

function isTauri(): boolean {
	if (typeof window === "undefined") return false;
	return (
		window.__TAURI__ !== undefined ||
		window.__TAURI_INTERNALS__ !== undefined ||
		window.location.hostname === "tauri.localhost"
	);
}

// Canonical shape: same-origin "" everywhere EXCEPT behind a Tauri gate,
// where the baked VITE_API_TARGET is used. Absolute backend URLs in plain
// browser tabs break on any non-localhost hostname (CORS).
const BASE = isTauri()
	? ((import.meta.env.VITE_API_TARGET as string | undefined) ?? "")
	: "";

export function apiBase(): string {
	return BASE;
}

/** Local calendar date as YYYY-MM-DD (modified times are local, not UTC). */
export function todayLocal(): string {
	const d = new Date();
	const m = String(d.getMonth() + 1).padStart(2, "0");
	const day = String(d.getDate()).padStart(2, "0");
	return `${d.getFullYear()}-${m}-${day}`;
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
	const r = await fetch(`${BASE}${path}`, {
		headers: { "content-type": "application/json" },
		...init,
	});
	if (!r.ok) throw new Error(`${path}: ${r.status}`);
	return (await r.json()) as T;
}

export interface CraftDemo {
	id: string;
	title: string;
	blurb: string;
	requires: string;
	topics?: string[];
	live?: boolean;
	/** Drives the app's own window and opens it by itself. */
	tour?: boolean;
	/** ISO date the demo shipped; empty for the original set. */
	added?: string;
}

export interface FlowStep {
	app: string;
	demo: string;
	note?: string;
	topic?: string;
	_key?: string;
}

export interface Flow {
	id: string;
	name: string;
	description?: string;
	status: string;
	blocked_reason?: string;
	steps: FlowStep[];
}

export interface RunStep {
	app?: string;
	argv?: string[];
	success?: boolean;
	returncode?: number;
	ms?: number;
	files?: string[];
}

/** One run as the backend describes it, for the gallery, the Depot and the player. */
export interface Run {
	app: string;
	demo: string;
	run_id: string;
	/** Where the run's files are served from, without a trailing slash. */
	base: string;
	name?: string;
	title?: string;
	family?: "core" | "community";
	maker?: string;
	started?: string | null;
	topic?: string;
	/** Missing on old runs that never recorded how they ended. */
	success?: boolean | null;
	message?: string;
	steps: RunStep[];
	artifacts: number;
	files: string[];
	inputs: string[];
	latest?: boolean;
	cover: { file: string; url: string; width: number; height: number } | null;
}

/** "Demo 1: timeline cut (pick a clip)" reads as "Timeline cut" once it is a caption. */
export function cleanTitle(title: string): string {
	const t = title
		.replace(/^Demo \d+: /, "")
		.replace(/ \((pick|try|name)\b[^)]*\)$/i, "");
	return t.charAt(0).toUpperCase() + t.slice(1);
}

export function shortTitle(run: Run): string {
	return cleanTitle(run.title || run.demo);
}

export function filesOf(n: number): string {
	return n === 1 ? "1 file" : `${n} files`;
}

/** Why a run failed, without the bookkeeping in front of it. */
export function reasonOf(run: Run): string {
	const said = (run.message ?? "").replace(
		/^[^:]+: \d+ CLI steps, \d+ artifacts; /,
		"",
	);
	return said
		? said.replace(/^(\d+) failed, first: /, "$1 failed, starting with ")
		: "No reason recorded";
}

/** "today", "yesterday" or a date, for the middle of a sentence. */
export function whenOf(run: Run): string {
	const t = new Date(run.started ?? "");
	if (Number.isNaN(t.getTime())) return "at an unknown time";
	const day = (d: Date) =>
		new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
	const ago = Math.round((day(new Date()) - day(t)) / 86_400_000);
	if (ago === 0) return "today";
	if (ago === 1) return "yesterday";
	return `on ${t.toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" })}`;
}

export function stampOf(run: Run): string {
	const t = new Date(run.started ?? "");
	return Number.isNaN(t.getTime())
		? "no date"
		: t.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

export interface CraftApp {
	key: string;
	name: string;
	installed: boolean;
	runnable: boolean;
	tagline: string;
	clone_of: string;
	description: string;
	gaps: string[];
	/** core = Storytold ArtCraft; community = third-party family member. */
	family?: "core" | "community";
	maker?: string;
	demos: CraftDemo[];
	/** Installed CLI version, read from the binary on this machine. */
	version?: string | null;
	/** CLI file mtime, local time, ISO-ish (YYYY-MM-DDTHH:MM:SS). */
	modified?: string | null;
	/** Last accepted baseline version; differs from `version` after an upgrade. */
	baseline_version?: string | null;
	/** True when the installed build differs from the accepted baseline. */
	drift?: boolean;
}
