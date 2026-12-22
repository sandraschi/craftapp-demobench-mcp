import {
	Check,
	ImageOff,
	Pause,
	Play,
	SkipBack,
	SkipForward,
	X,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { apiBase } from "../lib/api";
import { IMAGE_EXT } from "../lib/appMeta";

/** One line of the player: what ran, whether it worked, what it left behind. */
export interface PlayStep {
	id: string;
	label: string;
	detail?: string;
	ok: boolean;
	ms?: number;
	files: string[];
}

const SPEEDS = [0.5, 1, 2, 4];

function took(ms?: number): string {
	if (ms === undefined || ms === null) return "";
	return ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`;
}

const isPicture = (f: string) =>
	IMAGE_EXT.test(f) || f.toLowerCase().endsWith(".svg");

/**
 * A run, played back: the newest picture on the left, the steps on the right.
 * While a run is live, steps arrive from outside and the player keeps up.
 */
export default function Player({
	steps,
	base,
	cover,
	live = false,
	autoPlay = false,
	title,
	emptyNote = "This run kept no list of its steps. Run it once more to get one.",
}: {
	steps: PlayStep[];
	base: string;
	cover?: string | null;
	live?: boolean;
	autoPlay?: boolean;
	title: string;
	emptyNote?: string;
}) {
	const [cursor, setCursor] = useState(autoPlay || live ? 0 : steps.length);
	const [playing, setPlaying] = useState(autoPlay || live);
	const [speed, setSpeed] = useState(1);
	const list = useRef<HTMLOListElement>(null);

	const at = Math.min(cursor, steps.length);
	const finished = !live && at >= steps.length;

	useEffect(() => {
		if (!playing) return;
		if (at >= steps.length) {
			if (!live) setPlaying(false);
			return;
		}
		const timer = window.setTimeout(() => setCursor(at + 1), 1100 / speed);
		return () => window.clearTimeout(timer);
	}, [playing, at, steps.length, speed, live]);

	// Keep the current step in view without moving the page itself.
	useEffect(() => {
		const box = list.current;
		const row = box?.children[at - 1] as HTMLElement | undefined;
		if (!box || !row) return;
		const top = row.offsetTop - box.offsetTop;
		if (
			top < box.scrollTop ||
			top + row.offsetHeight > box.scrollTop + box.clientHeight
		)
			box.scrollTop = top - box.clientHeight / 2;
	}, [at]);

	const seen = steps.slice(0, at).flatMap((s) => s.files.filter(isPicture));
	const shot = finished ? (cover ?? seen.at(-1)) : seen.at(-1);
	const broken = steps.slice(0, at).some((s) => !s.ok);

	function toggle() {
		if (playing) {
			setPlaying(false);
			return;
		}
		if (at >= steps.length) setCursor(0);
		setPlaying(true);
	}

	return (
		<div
			data-testid="live-steps"
			className="grid overflow-hidden rounded-lg bg-black lg:grid-cols-[minmax(0,1fr)_minmax(300px,380px)]"
		>
			<div className="flex min-w-0 flex-col">
				<div className="flex h-[min(62vh,620px)] items-center justify-center max-lg:h-[min(48vh,420px)]">
					{shot ? (
						<img
							src={`${apiBase()}${base}/${shot}`}
							alt={`${title}: ${shot}`}
							data-testid="player-picture"
							className="h-full w-full object-contain"
						/>
					) : (
						<p className="flex max-w-[34ch] flex-col items-center gap-3 px-6 text-center text-muted">
							<ImageOff size={26} strokeWidth={1.5} aria-hidden="true" />
							{live
								? "Running. The picture shows up when the engine writes one."
								: finished
									? "This run made files, but no picture."
									: "No picture at this step yet."}
						</p>
					)}
				</div>
				<div className="flex flex-wrap items-center gap-2 px-4 py-3">
					<button
						type="button"
						data-testid="playback-rewind"
						aria-label="One step back"
						disabled={at === 0}
						onClick={() => {
							setPlaying(false);
							setCursor(at - 1);
						}}
						className="grid h-11 w-11 place-items-center rounded-lg text-paper hover:bg-raised disabled:opacity-35"
					>
						<SkipBack size={18} />
					</button>
					<button
						type="button"
						data-testid={playing ? "playback-pause" : "playback-play"}
						aria-label={playing ? "Pause" : "Play"}
						disabled={!steps.length && !live}
						onClick={toggle}
						className="grid h-11 w-11 place-items-center rounded-lg bg-accent text-ink hover:bg-white disabled:opacity-35"
					>
						{playing ? <Pause size={18} /> : <Play size={18} />}
					</button>
					<button
						type="button"
						data-testid="playback-next"
						aria-label="One step on"
						disabled={at >= steps.length}
						onClick={() => {
							setPlaying(false);
							setCursor(at + 1);
						}}
						className="grid h-11 w-11 place-items-center rounded-lg text-paper hover:bg-raised disabled:opacity-35"
					>
						<SkipForward size={18} />
					</button>
					<input
						type="range"
						data-testid="playback-scrub"
						aria-label="Step"
						min={0}
						max={Math.max(steps.length, 1)}
						value={at}
						onChange={(e) => {
							setPlaying(false);
							setCursor(Number(e.target.value));
						}}
						className="min-w-24 flex-1 accent-accent max-sm:order-first max-sm:h-8 max-sm:basis-full"
					/>
					<span className="text-sm tabular-nums text-muted max-sm:ml-auto">
						{at} of {steps.length}
					</span>
					<select
						data-testid="playback-speed"
						aria-label="Speed"
						value={speed}
						onChange={(e) => setSpeed(Number(e.target.value))}
						className="h-11 rounded-lg bg-raised px-3 text-sm"
					>
						{SPEEDS.map((s) => (
							<option key={s} value={s}>
								{s}x
							</option>
						))}
					</select>
				</div>
			</div>
			<div className="flex min-h-0 min-w-0 flex-col bg-surface">
				<p
					aria-live="polite"
					className={`px-5 pt-5 pb-3 font-semibold ${broken ? "text-fail" : ""}`}
				>
					{live
						? "Running now"
						: !steps.length
							? "No steps recorded"
							: broken
								? "A step failed"
								: finished
									? `All ${steps.length} steps worked`
									: playing
										? "Playing back"
										: "Paused"}
				</p>
				{steps.length === 0 && (
					<p className="px-5 pb-5 text-sm text-muted">
						{live ? "Waiting for the first step." : emptyNote}
					</p>
				)}
				<ol
					ref={list}
					className="min-h-0 flex-1 overflow-y-auto pb-3 max-lg:max-h-80 lg:h-0"
				>
					{steps.map((s, i) => (
						<li key={s.id}>
							<button
								type="button"
								onClick={() => {
									setPlaying(false);
									setCursor(i + 1);
								}}
								aria-current={i === at - 1 ? "step" : undefined}
								className={`flex w-full gap-3 px-5 py-2.5 text-left text-sm hover:bg-raised ${
									i === at - 1 ? "bg-raised" : ""
								} ${i >= at ? "opacity-45" : ""}`}
							>
								<span className="mt-0.5 shrink-0">
									{s.ok ? (
										<Check
											size={16}
											className="text-pass"
											aria-label="worked"
										/>
									) : (
										<X size={16} className="text-fail" aria-label="failed" />
									)}
								</span>
								<span className="min-w-0 flex-1">
									<span className="block break-words font-medium">
										{s.label}
									</span>
									{s.detail && (
										<span className="line-clamp-2 block break-all font-mono text-xs text-muted">
											{s.detail}
										</span>
									)}
									{s.files.length > 0 && (
										<span className="mt-0.5 block truncate text-xs text-muted">
											made {s.files.map((f) => f.split("/").pop()).join(", ")}
										</span>
									)}
								</span>
								<span className="shrink-0 text-xs tabular-nums text-muted">
									{took(s.ms)}
								</span>
							</button>
						</li>
					))}
				</ol>
			</div>
		</div>
	);
}
