import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { MockBadge } from "../components/AppLayout";
import { api, apiBase, type CraftApp, type Run, todayLocal } from "../lib/api";
import { appMeta } from "../lib/appMeta";
import { useBackend } from "../store/backend";

function Card({ a, run, today }: { a: CraftApp; run?: Run; today: string }) {
	const meta = appMeta(a.key);
	const built = a.modified ?? "";
	return (
		<li data-testid={`app-row-${a.key}`}>
			<Link to={`/craft/${a.key}`} className="group block">
				<span className="block aspect-[16/10] overflow-hidden rounded-[3px] bg-surface">
					{run?.cover ? (
						<img
							src={`${apiBase()}${run.cover.url}`}
							alt=""
							loading="lazy"
							className="h-full w-full object-cover object-top group-hover:brightness-110"
						/>
					) : (
						<span className="grid h-full place-items-center">
							<meta.icon
								size={36}
								strokeWidth={1.5}
								style={{ color: meta.hue }}
								className={a.installed ? "" : "opacity-40"}
							/>
						</span>
					)}
				</span>
				<span className="mt-2.5 flex flex-wrap items-center gap-x-2.5 gap-y-1">
					<span className="font-semibold">{a.name}</span>
					{!a.installed && <MockBadge />}
				</span>
				<span className="line-clamp-2 block text-[15px] text-muted group-hover:text-paper">
					{a.tagline}
				</span>
			</Link>
			<p className="mt-1 text-sm text-muted">
				{a.demos.length} {a.demos.length === 1 ? "demo" : "demos"}
				{a.version && `, ${a.version}`}
				{built &&
					`, built ${
						built.startsWith(today)
							? "today"
							: new Date(built).toLocaleDateString(undefined, {
									day: "numeric",
									month: "short",
								})
					}`}
				{a.drift && (
					<span data-testid={`app-drift-${a.key}`} className="text-warn">
						{" "}
						(accepted: {a.baseline_version ?? "none"})
					</span>
				)}
			</p>
		</li>
	);
}

export default function Apps() {
	const { apps, status } = useBackend();
	const [q, setQ] = useState("");
	const [runs, setRuns] = useState<Run[]>([]);
	const [kpis, setKpis] = useState<{ label: string; value: number | string }[]>(
		[],
	);
	const today = todayLocal();

	useEffect(() => {
		api<{ tiles: Run[] }>("/api/gallery?limit=200")
			.then((g) => setRuns(g.tiles ?? []))
			.catch(() => {});
		api<{ kpis: { label: string; value: number | string }[] }>("/api/dashboard")
			.then((d) => setKpis(d.kpis ?? []))
			.catch(() => {});
	}, []);

	const shown = useMemo(() => {
		const needle = q.trim().toLowerCase();
		return apps.filter((a) =>
			[a.name, a.tagline, a.clone_of, a.description]
				.join(" ")
				.toLowerCase()
				.includes(needle),
		);
	}, [apps, q]);
	const pictureOf = (a: CraftApp) => {
		for (const d of a.demos) {
			const run = runs.find(
				(r) => r.app === a.key && r.demo === d.id && r.success !== false,
			);
			if (run) return run;
		}
		return undefined;
	};
	const groups: [string, string, CraftApp[]][] = [
		[
			"Storytold ArtCraft",
			"The original family.",
			shown.filter((a) => a.family !== "community"),
		],
		[
			"sandraschi",
			"Independent apps, built to the same conventions.",
			shown.filter((a) => a.maker === "sandraschi"),
		],
		[
			"Community",
			"Built by others. SolidCraft updates itself in place, so its version can move between runs.",
			shown.filter((a) => a.family === "community" && a.maker !== "sandraschi"),
		],
	];
	const drift = apps.filter((a) => a.drift).length;

	return (
		<div>
			<h1 className="text-4xl font-semibold tracking-[-0.03em]">Apps</h1>
			{!apps.length && status !== "ready" ? (
				<p className="mt-3 text-muted" data-testid="apps-loading">
					{status === "down"
						? "The backend did not answer, so there is nothing to list."
						: "Asking every installed app for its version..."}
				</p>
			) : (
				<>
					<p className="mt-2 max-w-[68ch] text-muted">
						Versions are read from the programs on this machine, not from a
						release feed.{" "}
						{drift > 0 &&
							`${drift} changed since their version was last accepted; accept them with craft_commands(force=True).`}
					</p>
					<div className="mt-7 flex flex-wrap items-center gap-x-6 gap-y-3">
						<input
							type="search"
							aria-label="Find an app"
							value={q}
							onChange={(e) => setQ(e.target.value)}
							placeholder="Name, job or the program it replaces"
							data-testid="apps-filter"
							className="field w-[min(100%,340px)]"
						/>
						<span className="text-[15px] text-muted">
							{shown.length} of {apps.length}
						</span>
					</div>
					<div data-testid="apps-table">
						{groups.map(
							([name, note, list]) =>
								list.length > 0 && (
									<section key={name} className="mt-11">
										<h2 className="text-2xl font-semibold tracking-[-0.02em]">
											{name}
											<span className="ml-2.5 font-normal text-muted">
												{list.length}
											</span>
										</h2>
										<p className="mt-1 text-[15px] text-muted">{note}</p>
										<ul className="mt-5 grid grid-cols-[repeat(auto-fill,minmax(min(100%,250px),1fr))] gap-x-3.5 gap-y-8">
											{list.map((a) => (
												<Card
													key={a.key}
													a={a}
													run={pictureOf(a)}
													today={today}
												/>
											))}
										</ul>
									</section>
								),
						)}
						{shown.length === 0 && (
							<p className="mt-8 text-muted">No app matches "{q}".</p>
						)}
					</div>
				</>
			)}
			{kpis.length > 0 && (
				<dl className="mt-16 grid grid-cols-2 gap-x-6 gap-y-5 border-t border-line pt-6 sm:grid-cols-4">
					{kpis.map((k) => (
						<div
							key={k.label}
							data-testid={`kpi-${k.label.toLowerCase().replace(/\s+/g, "-")}`}
							className="flex flex-col-reverse"
						>
							<dt className="text-sm text-muted">{k.label}</dt>
							<dd className="text-2xl font-semibold tabular-nums">{k.value}</dd>
						</div>
					))}
				</dl>
			)}
		</div>
	);
}
