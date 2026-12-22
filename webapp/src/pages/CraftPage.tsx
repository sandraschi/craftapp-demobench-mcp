import { useCallback, useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { MockBadge } from "../components/AppLayout";
import ArtifactGrid from "../components/ArtifactGrid";
import Player from "../components/Player";
import {
	api,
	apiBase,
	cleanTitle,
	type Run,
	reasonOf,
	whenOf,
} from "../lib/api";
import { isNew } from "../lib/appMeta";
import { fromStep, useRun } from "../lib/useRun";
import { useBackend } from "../store/backend";

/** Run artifacts arrive as absolute paths; the artifact route wants run-relative ones. */
function relativeTo(files: string[], runDir?: string): string[] {
	const base = (runDir ?? "").replace(/\\/g, "/").replace(/\/$/, "");
	return files.map((f) => {
		const p = f.replace(/\\/g, "/");
		return base && p.startsWith(`${base}/`) ? p.slice(base.length + 1) : p;
	});
}

export default function CraftPage() {
	const { app = "" } = useParams();
	const [params, setParams] = useSearchParams();
	const { apps, status } = useBackend();
	const craft = apps.find((a) => a.key === app);
	const [topicPick, setTopicPick] = useState("");
	const [topicCustom, setTopicCustom] = useState("");
	const [latest, setLatest] = useState<Run[] | null>(null);
	const job = useRun();
	const { clear, result } = job;

	const demo =
		craft?.demos.find((d) => d.id === params.get("demo")) ?? craft?.demos[0];
	const last = latest?.find((r) => r.demo === demo?.id);
	const active = Boolean(job.jobId || job.running);
	const title = (demo && cleanTitle(demo.title)) ?? "";

	const load = useCallback(
		() =>
			api<{ tiles: Run[]; others: Run[] }>(`/api/gallery?limit=200&app=${app}`)
				.then((g) => setLatest([...g.tiles, ...g.others]))
				.catch(() => setLatest([])),
		[app],
	);
	// biome-ignore lint/correctness/useExhaustiveDependencies: refetch after each finished run
	useEffect(() => {
		load();
	}, [load, result]);
	// biome-ignore lint/correctness/useExhaustiveDependencies: another app or demo starts clean
	useEffect(() => {
		clear();
		setTopicPick("");
		setTopicCustom("");
	}, [app, demo?.id, clear]);

	if (!craft)
		return (
			<p className="text-muted">
				{apps.length === 0
					? status === "down"
						? "The backend did not answer. Start it with start.bat, then reload this page."
						: "Loading the apps..."
					: `There is no Craft app called ${app}.`}{" "}
				<Link to="/apps" className="text-paper underline underline-offset-4">
					All apps
				</Link>
			</p>
		);

	const files = active
		? relativeTo(result?.artifacts ?? [], result?.run_dir)
		: (last?.files ?? []);
	const base = active ? job.base : (last?.base ?? "");
	const errors = (result?.cli_steps ?? []).filter((s) => s.success === false);

	return (
		<div data-testid="craft-page">
			<section data-testid="craft-hero">
				<p className="text-muted">For people who use {craft.clone_of}</p>
				<h1 className="mt-1 flex flex-wrap items-center gap-3 text-5xl font-semibold tracking-[-0.04em]">
					{craft.name} {!craft.installed && <MockBadge />}
				</h1>
				<p className="mt-4 max-w-[68ch] text-[17px] text-[#cfccc5]">
					{craft.description || craft.tagline}
				</p>
				<p className="mt-3 text-[15px] text-muted">
					By {craft.maker ?? "Storytold"}
					{craft.installed
						? `, version ${craft.version ?? "unknown"} on this machine`
						: ", not installed on this machine"}
					{craft.drift && (
						<span className="text-warn">
							{" "}
							(last accepted: {craft.baseline_version ?? "none"})
						</span>
					)}
					.
				</p>
			</section>

			<div
				role="tablist"
				aria-label="Demos"
				className="mt-8 flex flex-wrap gap-2"
			>
				{craft.demos.map((d) => (
					<button
						key={d.id}
						type="button"
						role="tab"
						data-testid="demo-tab"
						aria-selected={d.id === demo?.id}
						onClick={() => setParams({ demo: d.id }, { replace: true })}
						className={`chip h-auto min-h-11 py-2 text-left ${d.id === demo?.id ? "chip-on" : ""}`}
					>
						{cleanTitle(d.title)}
						{isNew(d.added) && <span className="ml-1.5 opacity-65">new</span>}
					</button>
				))}
			</div>

			{demo && (
				<>
					<div className="mt-6">
						{active ? (
							<Player
								key={job.jobId || "starting"}
								steps={job.steps}
								base={job.base}
								cover={last?.run_id === job.jobId ? last?.cover?.file : null}
								live={job.running}
								autoPlay
								title={title}
							/>
						) : latest ? (
							<Player
								key={`${app}/${demo.id}/${last?.run_id ?? "none"}`}
								steps={(last?.steps ?? []).map(fromStep)}
								base={last?.base ?? ""}
								cover={last?.cover?.file}
								title={title}
								emptyNote={
									last
										? undefined
										: "This demo has not been run on this machine yet."
								}
							/>
						) : null}
					</div>

					<div className="mt-5 grid gap-x-10 gap-y-5 lg:grid-cols-[minmax(0,1fr)_minmax(300px,380px)]">
						<div>
							<p className="max-w-[72ch] text-[15px] text-muted">
								{demo.blurb}
							</p>
							<p
								data-testid="toast"
								aria-live="polite"
								className="mt-3 text-[15px]"
							>
								{job.note ||
									(result
										? result.message
										: active
											? ""
											: last
												? last.success === false
													? `Failed ${whenOf(last)}: ${reasonOf(last)}`
													: `Last run ${whenOf(last)}.`
												: "")}
							</p>
							{result?.ai_step?.text && (
								<details className="mt-3 text-[15px]">
									<summary className="cursor-pointer text-muted">
										What {result.ai_step.model} wrote
									</summary>
									<pre className="mt-2 max-h-60 overflow-auto whitespace-pre-wrap text-sm text-muted">
										{result.ai_step.text}
									</pre>
								</details>
							)}
							{errors.map((s) => (
								<pre
									key={`${(s.argv ?? []).join(" ")}-${s.ms}`}
									className="mt-3 max-h-60 overflow-auto rounded-lg bg-fail-ground p-4 text-sm whitespace-pre-wrap text-fail-ink"
								>
									{(s.argv ?? []).slice(0, 4).join(" ").slice(0, 200)}
									{"\n"}
									{(s.stderr || s.note || `exit code ${s.returncode}`).slice(
										-800,
									)}
								</pre>
							))}
						</div>
						<div className="flex flex-col gap-3">
							{demo.topics && demo.topics.length > 0 && (
								<>
									<label htmlFor="topic-pick" className="text-[15px]">
										Topic
									</label>
									<select
										id="topic-pick"
										data-testid="topic-pick"
										value={topicPick}
										onChange={(e) => setTopicPick(e.target.value)}
										className="field w-full"
									>
										<option value="">Surprise me</option>
										{demo.topics.map((t) => (
											<option key={t} value={t}>
												{t}
											</option>
										))}
									</select>
									<input
										data-testid="topic-custom"
										aria-label="Your own topic"
										value={topicCustom}
										onChange={(e) => setTopicCustom(e.target.value)}
										placeholder="Or your own topic"
										maxLength={200}
										className="field w-full"
									/>
								</>
							)}
							<div className="flex gap-3">
								<button
									type="button"
									data-testid="craft-run"
									onClick={() =>
										job.start(
											app,
											demo.id,
											topicCustom.trim() || topicPick,
											Boolean(demo.live),
										)
									}
									disabled={job.running || !craft.runnable}
									className="btn-solid flex-1"
								>
									{job.running ? "Running..." : "Run it now"}
								</button>
								{job.running && job.jobId && (
									<button
										type="button"
										data-testid="playback-cancel"
										onClick={job.cancel}
										className="btn-quiet"
									>
										Stop
									</button>
								)}
							</div>
							{!craft.runnable && (
								<p className="text-[15px] text-warn">
									{craft.name} has to be installed first.{" "}
									<Link
										to="/onboarding"
										className="underline underline-offset-4"
									>
										Install it
									</Link>
								</p>
							)}
							{craft.runnable && !craft.installed && (
								<p className="text-[15px] text-warn">
									{craft.name} is not installed. This demo runs on a fallback
									engine.
								</p>
							)}
						</div>
					</div>

					{files.length > 0 && (
						<section data-testid="craft-artifacts" className="mt-12">
							<h2 className="mb-5 text-2xl font-semibold tracking-[-0.02em]">
								Files from this run
							</h2>
							<ArtifactGrid
								files={files}
								urlFor={(f) => `${apiBase()}${base}/${f}`}
							/>
						</section>
					)}
				</>
			)}

			{craft.gaps.length > 0 && (
				<section className="mt-14">
					<h2 className="text-2xl font-semibold tracking-[-0.02em]">
						What we found missing
					</h2>
					<ul className="mt-4 grid grid-cols-[repeat(auto-fit,minmax(min(100%,290px),1fr))] gap-x-10">
						{craft.gaps.map((g) => (
							<li
								key={g}
								data-testid="gap-chip"
								className="border-t border-line py-3 text-[15px] text-muted"
							>
								{g}
							</li>
						))}
					</ul>
				</section>
			)}
		</div>
	);
}
