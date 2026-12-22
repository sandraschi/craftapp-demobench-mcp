import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import Mosaic from "../components/Mosaic";
import {
	api,
	apiBase,
	cleanTitle,
	filesOf,
	type Run,
	shortTitle,
	whenOf,
} from "../lib/api";
import { isNew } from "../lib/appMeta";
import { useBackend } from "../store/backend";

type Show = "all" | "storytold" | "sandraschi" | "community" | "failed";

/** Dark pictures that fade into the page; the first one that exists opens the gallery. */
const HEROES = [
	"splat/info-inspect",
	"film/timeline-cut",
	"light/grade-pelican",
];

function makerOf(run: Run): Show {
	if (run.maker === "sandraschi") return "sandraschi";
	return run.family === "community" ? "community" : "storytold";
}

const watch = (run: Run) => `/hands-in?run=${run.app}/${run.demo}`;

export default function Dashboard() {
	const { apps, missing, health, status } = useBackend();
	const [tiles, setTiles] = useState<Run[]>([]);
	const [others, setOthers] = useState<Run[]>([]);
	const [state, setState] = useState<"loading" | "ready" | "failed">("loading");
	const [show, setShow] = useState<Show>("all");
	const [everything, setEverything] = useState(false);

	useEffect(() => {
		api<{ tiles: Run[]; others: Run[] }>("/api/gallery?limit=200")
			.then((g) => {
				setTiles(g.tiles ?? []);
				setOthers(g.others ?? []);
				setState("ready");
			})
			.catch(() => setState("failed"));
	}, []);

	const hero = useMemo(
		() =>
			HEROES.map((h) =>
				tiles.find((t) => `${t.app}/${t.demo}` === h && t.success !== false),
			).find(Boolean) ?? tiles.find((t) => t.success !== false),
		[tiles],
	);
	const failed = useMemo(
		() => [...tiles, ...others].filter((r) => r.success === false),
		[tiles, others],
	);
	const good = useMemo(() => tiles.filter((r) => r.success !== false), [tiles]);
	const plain = others.filter((r) => r.success !== false);
	const passed = good.length + plain.length;

	// One picture per app first, so no app floods the page.
	const firsts = useMemo(() => {
		const order = new Map(
			apps.flatMap((a) => a.demos.map((d, i) => [`${a.key}/${d.id}`, i])),
		);
		const rank = (r: Run) => order.get(`${r.app}/${r.demo}`) ?? 99;
		const best = new Map<string, Run>();
		for (const r of good) {
			const held = best.get(r.app);
			if (!held || rank(r) < rank(held)) best.set(r.app, r);
		}
		return good.filter((r) => best.get(r.app) === r);
	}, [good, apps]);

	const pool = everything || show !== "all" ? good : firsts;
	const shown =
		show === "failed"
			? failed
			: show === "all"
				? [...pool, ...failed]
				: [...pool, ...failed].filter((r) => makerOf(r) === show);
	const count = (s: Show) =>
		s === "failed"
			? failed.length
			: s === "all"
				? good.length + failed.length
				: [...good, ...failed].filter((r) => makerOf(r) === s).length;
	const filters: [Show, string][] = [
		["all", "Everything"],
		["storytold", "Storytold"],
		["sandraschi", "sandraschi"],
		["community", "Community"],
		["failed", "Failed"],
	];
	const fresh = apps.flatMap((a) =>
		a.demos.filter((d) => isNew(d.added)).map((d) => ({ app: a, demo: d })),
	);

	return (
		<div data-testid="dashboard">
			{hero?.cover ? (
				<section className="relative flex min-h-[600px] items-end overflow-hidden bg-black max-sm:min-h-[640px]">
					<img
						src={`${apiBase()}${hero.cover.url}`}
						alt={`${hero.name}: ${shortTitle(hero)}`}
						className="absolute top-0 right-0 h-full w-[min(960px,100%)] object-cover object-[50%_30%] max-lg:h-[62%]"
					/>
					<div className="absolute inset-0 bg-linear-to-t from-black from-45% via-black/70 via-55% to-transparent to-75% lg:hidden" />
					<div className="page-x relative max-w-[640px] py-12">
						<h1 className="text-[clamp(42px,5.2vw,72px)] leading-none font-semibold tracking-[-0.045em] text-balance">
							Every Craft app, run for real.
						</h1>
						<p className="mt-5 max-w-[40ch] text-lg text-[#cfccc5]">
							{hero.name} made this picture on this machine {whenOf(hero)}
							{hero.steps.length > 1 ? `, in ${hero.steps.length} steps` : ""}.
							Every picture below came out of an installed app the same way.
						</p>
						<div className="mt-7 flex flex-wrap gap-3">
							<Link
								to={`${watch(hero)}&go=1`}
								data-testid="hero-cta"
								className="btn-solid"
							>
								Run it again
							</Link>
							<Link to={watch(hero)} className="btn-quiet">
								Watch the steps
							</Link>
						</div>
					</div>
				</section>
			) : (
				<section className="page-x bg-black pt-14 pb-16">
					<h1 className="max-w-[14ch] text-[clamp(42px,5.2vw,72px)] leading-none font-semibold tracking-[-0.045em]">
						Every Craft app, run for real.
					</h1>
					<p
						className="mt-5 max-w-[52ch] text-lg text-[#cfccc5]"
						role={state === "failed" ? "alert" : undefined}
					>
						{state === "loading"
							? "Looking for finished runs..."
							: state === "failed"
								? "The backend did not answer. Start it with start.bat, then reload this page."
								: "Nothing has been run on this machine yet. Run any demo and its picture opens this page."}
					</p>
					{state === "ready" && (
						<Link
							to="/hands-in"
							data-testid="hero-cta"
							className="btn-solid mt-7"
						>
							Run a first demo
						</Link>
					)}
				</section>
			)}

			<div className="page-x pt-11 pb-16">
				<div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-4">
					<fieldset className="flex flex-wrap gap-2">
						<legend className="sr-only">Show runs by maker</legend>
						{filters.map(([id, label]) => (
							<button
								key={id}
								type="button"
								data-testid={`filter-${id}`}
								aria-pressed={show === id}
								onClick={() => setShow(id)}
								className={`chip ${show === id ? "chip-on" : ""}`}
							>
								{label}
								<span className="ml-1.5 opacity-65">{count(id)}</span>
							</button>
						))}
					</fieldset>
					<p className="text-[15px] text-muted" data-testid="gallery-status">
						{health
							? `${health.installed} of ${health.apps} apps installed.`
							: status === "down"
								? "Backend not reachable."
								: "Connecting..."}
						{state === "ready" &&
							passed + failed.length > 0 &&
							` ${passed} of ${passed + failed.length} demos passed their last run.`}
					</p>
				</div>

				{missing.length > 0 && (
					<p className="mt-4 text-[15px] text-muted">
						{missing.slice(0, 5).join(", ")}
						{missing.length > 5 ? ` and ${missing.length - 5} more` : ""}{" "}
						{missing.length === 1 ? "is" : "are"} not installed here.{" "}
						<Link
							to="/onboarding"
							data-testid="onboarding-cta"
							className="text-paper underline underline-offset-4"
						>
							Install {missing.length === 1 ? "it" : "them"}
						</Link>
					</p>
				)}

				<div className="mt-8">
					<Mosaic runs={shown} linkFor={watch} testid="contact-sheet" />
					{state === "ready" && shown.length === 0 && (
						<p className="py-10 text-muted">
							{show === "failed"
								? "Nothing failed its last run."
								: "No pictures from this maker yet."}
						</p>
					)}
				</div>
				{show === "all" && good.length > firsts.length && (
					<button
						type="button"
						data-testid="gallery-more"
						onClick={() => setEverything((v) => !v)}
						className="btn-quiet mt-9"
					>
						{everything
							? "Show one per app"
							: `Show all ${good.length} pictures`}
					</button>
				)}

				{plain.length > 0 && show === "all" && (
					<section className="mt-18" data-testid="gallery-plain">
						<h2 className="text-3xl font-semibold tracking-[-0.03em]">
							Worked, with nothing to look at
						</h2>
						<p className="mt-2 max-w-[60ch] text-muted">
							Some engines answer in rows and files. These ran as well.
						</p>
						<ul className="mt-5 grid grid-cols-[repeat(auto-fit,minmax(min(100%,290px),1fr))] gap-x-10">
							{plain.map((r) => (
								<li key={`${r.app}/${r.demo}`} className="border-t border-line">
									<Link to={watch(r)} className="group block py-4">
										<span className="font-semibold">{r.name}</span>
										<span className="mt-0.5 block text-muted group-hover:text-paper">
											{shortTitle(r)}
										</span>
										<span className="mt-0.5 block text-sm text-muted">
											{r.steps.length > 0 &&
												`${r.steps.length} ${r.steps.length === 1 ? "step" : "steps"}, `}
											{filesOf(r.artifacts)}
										</span>
									</Link>
								</li>
							))}
						</ul>
					</section>
				)}

				{fresh.length > 0 && show === "all" && (
					<section className="mt-18" data-testid="whats-new">
						<h2 className="text-3xl font-semibold tracking-[-0.03em]">
							New in the last three weeks
						</h2>
						<ul className="mt-5 grid grid-cols-[repeat(auto-fit,minmax(min(100%,290px),1fr))] gap-x-10">
							{fresh.map(({ app, demo }) => (
								<li
									key={`${app.key}/${demo.id}`}
									className="border-t border-line"
								>
									<Link
										to={`/craft/${app.key}?demo=${demo.id}`}
										className="group block py-4"
									>
										<span className="font-semibold">{app.name}</span>
										<span className="mt-0.5 block text-muted group-hover:text-paper">
											{cleanTitle(demo.title)}
										</span>
									</Link>
								</li>
							))}
						</ul>
					</section>
				)}

				<p className="mt-16 text-muted">
					One app's output can be the next one's input.{" "}
					<Link
						to="/flows"
						data-testid="flows-cta"
						className="text-paper underline underline-offset-4"
					>
						Chain apps in a flow
					</Link>
				</p>
			</div>
		</div>
	);
}
