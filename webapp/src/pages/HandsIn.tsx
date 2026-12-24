import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import Player from "../components/Player";
import {
	api,
	apiBase,
	cleanTitle,
	type Run,
	reasonOf,
	whenOf,
} from "../lib/api";
import { appMeta } from "../lib/appMeta";
import { fromStep, useRun } from "../lib/useRun";
import { useBackend } from "../store/backend";

/** The player: watch a demo's last run step by step, or run it now and follow along. */
export default function HandsIn() {
	const { apps } = useBackend();
	const [params, setParams] = useSearchParams();
	const [runs, setRuns] = useState<Run[] | null>(null);
	const [failed, setFailed] = useState(false);
	const job = useRun();
	const { start } = job;

	const load = useCallback(
		() =>
			api<{ tiles: Run[]; others: Run[] }>("/api/gallery?limit=200")
				.then((g) => setRuns([...g.tiles, ...g.others]))
				.catch(() => setFailed(true)),
		[],
	);
	// biome-ignore lint/correctness/useExhaustiveDependencies: a finished run brings its picture
	useEffect(() => {
		load();
	}, [load, job.result]);

	const live = useMemo(
		() =>
			apps.flatMap((a) =>
				a.demos
					.filter((d) => d.live || d.tour)
					.map((d) => ({ app: a, demo: d })),
			),
		[apps],
	);
	const wanted = params.get("run") ?? "";
	const picked =
		wanted || (live[0] ? `${live[0].app.key}/${live[0].demo.id}` : "");
	const [appKey = "", demoId = ""] = picked.split("/");
	const app = apps.find((a) => a.key === appKey);
	const demo = app?.demos.find((d) => d.id === demoId);
	const last = runs?.find((r) => r.app === appKey && r.demo === demoId);
	const active = Boolean(job.jobId || job.running);
	const title = (demo && cleanTitle(demo.title)) ?? last?.title ?? demoId;

	// The gallery's "Run it again" lands here and starts at once, one time only.
	const started = useRef("");
	useEffect(() => {
		if (params.get("go") !== "1" || !demo || started.current === picked) return;
		started.current = picked;
		setParams({ run: picked }, { replace: true });
		start(appKey, demoId, "", Boolean(demo.live));
	}, [params, setParams, demo, picked, appKey, demoId, start]);

	function choose(key: string) {
		job.clear();
		setParams({ run: key });
		window.scrollTo({ top: 0 });
	}

	return (
		<div data-testid="hands-in-page">
			{demo && app ? (
				<>
					<div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
						<div className="min-w-0">
							<p className="text-muted">
								<Link to={`/craft/${app.key}`} className="hover:text-paper">
									{app.name}
								</Link>
							</p>
							<h1 className="mt-1 max-w-[26ch] text-4xl font-semibold tracking-[-0.03em] text-balance">
								{title}
							</h1>
						</div>
						<div className="flex flex-wrap items-center gap-3">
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
							<button
								type="button"
								data-testid="hands-in-run"
								disabled={job.running || !app.runnable}
								onClick={() => start(app.key, demo.id, "", Boolean(demo.live))}
								className="btn-solid"
							>
								{job.running ? "Running..." : "Run it now"}
							</button>
						</div>
					</div>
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
						) : (
							(last || runs || failed) && (
								<Player
									key={`${picked}/${last?.run_id ?? "none"}`}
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
							)
						)}
					</div>
					<div className="mt-4 flex flex-wrap justify-between gap-x-10 gap-y-2 text-[15px]">
						<p className="max-w-[72ch] text-muted">{demo.blurb}</p>
						<p aria-live="polite" data-testid="toast" className="text-muted">
							{job.note ||
								(job.result
									? job.result.success
										? "Finished. The files are in the Depot."
										: job.result.message
									: active
										? ""
										: last
											? last.success === false
												? `Failed ${whenOf(last)}: ${reasonOf(last)}`
												: `Last run ${whenOf(last)}.`
											: "")}
						</p>
					</div>
					{!app.runnable && (
						<p className="mt-2 text-[15px] text-warn">
							{app.name} is not installed here, so it cannot run.{" "}
							<Link to="/onboarding" className="underline underline-offset-4">
								Install it
							</Link>
						</p>
					)}
				</>
			) : (
				<>
					<h1 className="text-4xl font-semibold tracking-[-0.03em]">
						Hands-in
					</h1>
					<p className="mt-3 text-muted">
						{failed
							? "The backend did not answer. Start it with start.bat, then reload this page."
							: apps.length
								? `There is no demo called ${picked}. Pick one below.`
								: "Loading the demos..."}
					</p>
				</>
			)}

			{live.length > 0 && (
				<section className="mt-14">
					<h2 className="text-2xl font-semibold tracking-[-0.02em]">
						Worth watching
					</h2>
					<ul className="mt-5 grid grid-cols-[repeat(auto-fill,minmax(min(100%,210px),1fr))] gap-x-3.5 gap-y-6">
						{live.map(({ app: a, demo: d }) => {
							const key = `${a.key}/${d.id}`;
							const run = runs?.find((r) => r.app === a.key && r.demo === d.id);
							const meta = appMeta(a.key);
							return (
								<li key={key}>
									<button
										type="button"
										data-testid="hands-in-card"
										aria-pressed={key === picked}
										onClick={() => choose(key)}
										className="group block w-full text-left"
									>
										<span
											className={`block aspect-[16/10] overflow-hidden rounded-[3px] bg-surface ${
												key === picked ? "ring-2 ring-accent" : ""
											}`}
										>
											{run?.cover ? (
												<img
													src={`${apiBase()}${run.cover.url}`}
													alt=""
													loading="lazy"
													className="h-full w-full object-cover object-top group-hover:brightness-110"
												/>
											) : (
												<span className="grid h-full place-items-center">
													<meta.icon size={30} style={{ color: meta.hue }} />
												</span>
											)}
										</span>
										<span className="mt-2 block font-semibold">{a.name}</span>
										<span className="line-clamp-2 block text-sm text-muted group-hover:text-paper">
											{cleanTitle(d.title)}
										</span>
									</button>
								</li>
							);
						})}
					</ul>
				</section>
			)}
		</div>
	);
}
