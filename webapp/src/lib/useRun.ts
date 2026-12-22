import { useCallback, useState } from "react";
import type { PlayStep } from "../components/Player";
import { api, apiBase, type RunStep } from "./api";

export interface FocusInfo {
	ok: boolean;
	reason?: string | null;
	window?: string;
	launched?: boolean;
	maximized?: boolean;
	foreground?: boolean;
}

export interface RunResult {
	success: boolean;
	message: string;
	recovery?: string;
	ai_step?: {
		success: boolean;
		model?: string;
		text?: string;
		skipped?: boolean;
		ms?: number;
		reason?: string;
	};
	cli_steps?: (RunStep & { stderr?: string; note?: string })[];
	artifacts?: string[];
	run_dir?: string;
}

interface LiveEvent {
	kind: string;
	focus?: FocusInfo;
	status?: string;
	success?: boolean;
	skipped?: boolean;
	model?: string;
	ms?: number;
	argv?: string[];
	files?: string[];
	error?: string;
	result?: RunResult;
}

function focusLabel(focus?: FocusInfo): string {
	if (!focus?.ok) return `Window not available: ${focus?.reason ?? "unknown"}`;
	const verb = focus.launched ? "Opened" : "Raised";
	return `${verb} the ${focus.window || "app"} window`;
}

/** A command line, split into the verb people read and the rest. */
export function fromStep(s: RunStep, i: number): PlayStep {
	const argv = s.argv ?? [];
	const app = s.app ? `${s.app} ` : "";
	// "--project cut.fcproj render ..." is about render, not about --project.
	let verb = 0;
	while (argv[verb]?.startsWith("-") && verb + 2 < argv.length) verb += 2;
	const rest = argv.filter((_, n) => n !== verb);
	return {
		id: `${i}-${argv[0] ?? ""}`,
		label: `${app}${argv[verb] ?? "step"}`,
		detail: rest.join(" ").slice(0, 200),
		ok: s.success !== false,
		ms: s.ms,
		files: s.files ?? [],
	};
}

function fromEvent(e: LiveEvent, i: number): PlayStep | null {
	if (e.kind === "step")
		return fromStep(
			{ argv: e.argv, success: e.success, ms: e.ms, files: e.files },
			i,
		);
	if (e.kind === "focus")
		return {
			id: `${i}-focus`,
			label: focusLabel(e.focus),
			ok: Boolean(e.focus?.ok),
			files: [],
		};
	if (e.kind === "ai" && !e.skipped)
		return {
			id: `${i}-ai`,
			label: `Asked ${e.model}`,
			ok: Boolean(e.success),
			ms: e.ms,
			files: [],
		};
	return null;
}

/** Starts a demo as a job and follows its events. */
export function useRun() {
	const [running, setRunning] = useState(false);
	const [jobId, setJobId] = useState("");
	const [base, setBase] = useState("");
	const [steps, setSteps] = useState<PlayStep[]>([]);
	const [result, setResult] = useState<RunResult | null>(null);
	const [note, setNote] = useState("");

	const clear = useCallback(() => {
		setJobId("");
		setSteps([]);
		setResult(null);
		setNote("");
	}, []);

	const start = useCallback(
		async (app: string, demo: string, topic = "", focus = false) => {
			clear();
			setRunning(true);
			try {
				const created = await api<{
					success: boolean;
					job?: { id: string };
					message?: string;
				}>("/api/jobs", {
					method: "POST",
					body: JSON.stringify({ app, demo, topic, focus }),
				});
				if (!created.success || !created.job)
					throw new Error(created.message ?? "the bench refused the run");
				const id = created.job.id;
				setJobId(id);
				setBase(`/api/artifacts/${app}/${demo}/jobs/${id}`);
				const response = await fetch(`${apiBase()}/api/jobs/${id}/events`);
				if (!response.body) throw new Error("the event stream stayed empty");
				const reader = response.body.getReader();
				const decoder = new TextDecoder();
				let buffer = "";
				let count = 0;
				for (;;) {
					const { done, value } = await reader.read();
					if (done) break;
					buffer += decoder.decode(value, { stream: true });
					const chunks = buffer.split("\n\n");
					buffer = chunks.pop() ?? "";
					for (const chunk of chunks) {
						const line = chunk.split("\n").find((l) => l.startsWith("data: "));
						if (!line) continue;
						const event = JSON.parse(line.slice(6)) as LiveEvent;
						if (event.kind === "done") {
							if (event.result) setResult(event.result);
							if (event.status === "cancelled") setNote("Stopped.");
							else if (!event.result && event.error) setNote(event.error);
							continue;
						}
						if (event.kind === "error") {
							setNote(event.error ?? "The run ended with an error.");
							continue;
						}
						const step = fromEvent(event, count++);
						if (step) setSteps((prev) => [...prev, step]);
					}
				}
			} catch (e) {
				setNote(`The run did not start: ${e instanceof Error ? e.message : e}`);
			} finally {
				setRunning(false);
			}
		},
		[clear],
	);

	const cancel = useCallback(async () => {
		if (!jobId) return;
		try {
			await api(`/api/jobs/${jobId}/cancel`, { method: "POST" });
			setNote("Stopping after the current step.");
		} catch (e) {
			setNote(`Could not stop it: ${e instanceof Error ? e.message : e}`);
		}
	}, [jobId]);

	return { running, jobId, base, steps, result, note, start, cancel, clear };
}
