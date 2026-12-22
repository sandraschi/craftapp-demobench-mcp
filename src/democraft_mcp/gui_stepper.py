"""GUI stepper: drive a Craft app window through Windows UI Automation, one logged step at a time.

The CLI demos ask an app's engine for work. This module is the other half: it opens the real
window, finds controls and acts on them, so a person can watch the app's own GUI do the steps.

Controls are found by their automation id first (stable, the same in every UI language, set with
`craft_biz_ui::a11y` in the app) and by visible text only as a fallback. Every step records how
the control was found, what was done, whether it worked, and a screenshot. The first failed
step stops the run: later steps would only act on an unknown state.

pywinauto is an optional extra (`uv sync --extra gui`). Nothing here runs at import time.
Only the process this module started is ever terminated; a window that was already open is
never closed.
"""

from __future__ import annotations

import json
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

TAB = "TabItem"
BUTTON = "Button"
EDIT = "Edit"


class GuiDriverMissing(RuntimeError):
    """pywinauto (or Pillow) is not installed."""


class GuiStepFailed(RuntimeError):
    """A step did not do what it should. The run stops here."""


@dataclass
class Step:
    n: int
    action: str
    target: str
    found_by: str  # id | text | -
    ok: bool
    detail: str
    shot: str = ""
    ms: int = 0


def gui_exe_for(cli_path: Path) -> Path:
    """`x-cli.exe` or `x-mcp.exe` -> `x.exe` beside it."""
    name = cli_path.name
    for suffix in ("-cli.exe", "-mcp.exe"):
        if name.lower().endswith(suffix):
            return cli_path.with_name(name[: -len(suffix)] + ".exe")
    return cli_path


def _dpi_aware() -> None:
    """Window rectangles from UI Automation are physical pixels; make the screen grab agree.

    Without this a scaled display crops and pads every screenshot. Safe to repeat: Windows
    refuses a second call and that is fine.
    """
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:  # noqa: BLE001 - already set, or not Windows
        pass


def require_driver() -> None:
    try:
        import PIL.ImageGrab  # noqa: F401
        import pywinauto  # noqa: F401
    except ImportError as e:  # pragma: no cover - depends on the machine
        raise GuiDriverMissing(
            f"GUI demos need pywinauto and Pillow ({e.name} is missing). "
            "Install with: uv sync --extra gui"
        ) from e


def steps_markdown(title: str, steps: list[Step], note: str = "") -> str:
    lines = [f"# {title}", ""]
    if note:
        lines += [note, ""]
    done = sum(1 for s in steps if s.ok)
    lines += [f"{done} of {len(steps)} steps passed.", ""]
    lines += ["| # | Step | Control | Found by | Result | Time |", "|---|---|---|---|---|---|"]
    for s in steps:
        result = ("ok: " if s.ok else "FAILED: ") + s.detail.replace("|", "/")
        lines.append(f"| {s.n} | {s.action} | {s.target} | {s.found_by} | {result} | {s.ms} ms |")
    shots = [s for s in steps if s.shot]
    if shots:
        lines += ["", "## Screenshots", ""]
        for s in shots:
            lines += [f"**{s.n}. {s.action} {s.target}**", "", f"![step {s.n}]({s.shot})", ""]
    return "\n".join(lines) + "\n"


class GuiSession:
    """One launched app window. Use as a context manager."""

    def __init__(
        self,
        exe: Path,
        run_dir: Path,
        title: str,
        startup_s: float = 30.0,
        settle_s: float = 0.8,
    ) -> None:
        self.exe = exe
        self.run_dir = run_dir
        self.title = title
        self.startup_s = startup_s
        self.settle_s = settle_s
        self.steps: list[Step] = []
        self._proc: subprocess.Popen | None = None
        # pywinauto builds its objects at run time, so there is no static type to name.
        self.spec: Any = None  # lazy pywinauto specification: only for the slow text search
        # The resolved window wrapper: every call on `spec` searches again (~2 s).
        self.win: Any = None

    # ------------------------------------------------------------------ lifecycle

    def __enter__(self) -> GuiSession:
        require_driver()
        _dpi_aware()
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self._proc = subprocess.Popen(  # noqa: S603 - absolute path, no shell
            [str(self.exe)],
            cwd=str(self.exe.parent),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self._step("launch", self.exe.name, "-", self._attach, wait_after=False)
        return self

    def __exit__(self, *exc) -> None:
        proc = self._proc
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:  # pragma: no cover
                proc.kill()

    def _attach(self) -> tuple[str, str]:
        from pywinauto import Application

        proc = self._proc
        if proc is None:
            raise GuiStepFailed("the app was never started")
        deadline = time.monotonic() + self.startup_s
        last: Exception | None = None
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise GuiStepFailed(f"{self.exe.name} exited with code {proc.returncode}")
            try:
                app = Application(backend="uia").connect(process=proc.pid, timeout=2)
                spec = app.window(title_re=f"^{self.title}")
                win = spec.wrapper_object()
                if not win.is_visible():
                    raise RuntimeError("window exists but is not visible yet")
                self.spec = spec
                self.win = win
                # A window larger than the screen would be clipped in every screenshot.
                import ctypes

                ctypes.windll.user32.ShowWindow(int(win.handle), 3)  # SW_MAXIMIZE
                time.sleep(self.settle_s * 2)
                return "-", f"window '{self.title}' of pid {proc.pid} is visible"
            except Exception as e:  # noqa: BLE001 - polling until the window exists
                last = e
                time.sleep(0.5)
        raise GuiStepFailed(f"no '{self.title}' window within {self.startup_s:.0f}s ({last})")

    # ------------------------------------------------------------------ plumbing

    def _step(self, action: str, target: str, found: str, fn, wait_after: bool = True) -> Step:
        n = len(self.steps) + 1
        t0 = time.monotonic()
        try:
            found_by, detail = fn()
            ok = True
        except GuiStepFailed as e:
            found_by, detail, ok = found, str(e), False
        except Exception as e:  # noqa: BLE001 - any driver error is a failed step
            found_by, detail, ok = found, f"{type(e).__name__}: {e}", False
        if ok and wait_after:
            time.sleep(self.settle_s)
        step = Step(n, action, target, found_by, ok, detail, ms=int((time.monotonic() - t0) * 1000))
        self.steps.append(step)
        if not ok:
            raise GuiStepFailed(f"step {n} ({action} {target}): {detail}")
        return step

    def _front(self) -> None:
        if self.win.is_minimized():
            self.win.restore()
        self.win.set_focus()

    def _fast_find(self, aid: str | None, text: str | None, ctype: str | None):
        """One native UIA FindFirst call. pywinauto's child_window walks the whole tree over
        COM (seconds per lookup on an egui window); FindFirst answers in milliseconds."""
        from pywinauto.controls.uiawrapper import UIAWrapper
        from pywinauto.uia_defines import IUIA
        from pywinauto.uia_element_info import UIAElementInfo

        ui: Any = IUIA()
        dll = ui.UIA_dll

        def cond(prop: int, value):
            return ui.iuia.CreatePropertyCondition(prop, value)

        parts = []
        if aid:
            parts.append(cond(dll.UIA_AutomationIdPropertyId, aid))
        if text:
            parts.append(cond(dll.UIA_NamePropertyId, text))
        if ctype:
            parts.append(cond(dll.UIA_ControlTypePropertyId, ui.known_control_types[ctype]))
        if not parts:
            return None
        combined = parts[0]
        for extra in parts[1:]:
            combined = ui.iuia.CreateAndCondition(combined, extra)
        el = self.win.element_info.element.FindFirst(dll.TreeScope_Descendants, combined)
        return UIAWrapper(UIAElementInfo(el)) if el else None

    def _find(self, aid: str | None, text: str | None, ctype: str | None) -> tuple[Any, str]:
        tries = []
        if aid:
            tries.append(("id", aid, None))
        if text:
            tries.append(("text", None, text))
        for how, a, t in tries:
            try:
                found = self._fast_find(a, t, ctype)
            except Exception:  # noqa: BLE001 - fall back to the slow search below
                found = None
            if found is not None:
                return found, how
            kw = {"auto_id": a} if a else {"title": t}
            if ctype:
                kw["control_type"] = ctype
            hit = self.spec.child_window(found_index=0, **kw)
            if hit.exists(timeout=1):
                return hit.wrapper_object(), how
        raise GuiStepFailed(f"control not found (id={aid!r}, text={text!r})")

    # ------------------------------------------------------------------ actions

    def shot(self, name: str) -> Step:
        """Screenshot of the window, saved beside the report."""

        file = f"{len(self.steps) + 1:02d}-{name}.png"

        def run():
            from PIL import ImageGrab

            self._front()
            time.sleep(0.3)
            r = self.win.rectangle()
            img = ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom), all_screens=True)
            img.save(self.run_dir / file)
            return "-", f"{img.width}x{img.height} px -> {file}"

        step = self._step("screenshot", name, "-", run, wait_after=False)
        step.shot = file
        return step

    def click(
        self,
        aid: str | None = None,
        text: str | None = None,
        ctype: str | None = None,
        optional: bool = False,
    ) -> Step:
        """Click a control. With `optional`, a control that is not there is a pass (a first-run
        dialog that is not showing, say); anything else that goes wrong still fails."""

        def run():
            try:
                ctrl, how = self._find(aid, text, ctype)
            except GuiStepFailed:
                if optional:
                    return "-", "not shown, nothing to click"
                raise
            # Patterns first: they act without moving the mouse. egui tabs offer only Toggle.
            for method in ("invoke", "select", "toggle", "click_input"):
                try:
                    if method == "invoke":
                        ctrl.invoke()
                    elif method == "select":
                        ctrl.iface_selection_item.Select()
                    elif method == "toggle":
                        ctrl.iface_toggle.Toggle()
                    else:
                        self._front()
                        ctrl.click_input()
                    return how, f"{method} on '{ctrl.window_text()}'"
                except Exception:  # noqa: BLE001 - try the next pattern
                    continue
            raise GuiStepFailed("control offers no invoke, select or click")

        return self._step("click", aid or text or "?", "id" if aid else "text", run)

    def type_text(self, aid: str, value: str, text: str | None = None) -> Step:
        def run():
            ctrl, how = self._find(aid, text, EDIT)
            ctrl.set_edit_text(value)
            # egui applies the edit on its next frame, so poll instead of reading at once.
            deadline = time.monotonic() + 3.0
            got = ctrl.get_value()
            while got != value and time.monotonic() < deadline:
                time.sleep(0.15)
                got = ctrl.get_value()
            if got != value:
                raise GuiStepFailed(f"typed {value!r} but the field holds {got!r}")
            return how, f"field holds {value!r}" if value else "field cleared"

        return self._step("type", aid, "id", run)

    def expect_selected(self, aid: str, selected: bool = True, ctype: str = TAB) -> Step:
        def run():
            ctrl, how = self._find(aid, None, ctype)
            try:
                now = bool(ctrl.iface_selection_item.CurrentIsSelected)
            except Exception:  # noqa: BLE001 - egui tabs report selection as toggle state
                now = ctrl.iface_toggle.CurrentToggleState == 1
            if now != selected:
                raise GuiStepFailed(f"'{ctrl.window_text()}' selected={now}, expected {selected}")
            return how, f"'{ctrl.window_text()}' selected={now}"

        return self._step("expect selected", aid, "id", run, wait_after=False)

    def expect_label(
        self, aid: str, differs_from: str | None = None, equals: str | None = None
    ) -> tuple[Step, str]:
        out = {}

        def run():
            ctrl, how = self._find(aid, None, None)
            label = ctrl.window_text()
            if equals is not None and label != equals:
                raise GuiStepFailed(f"label is {label!r}, expected {equals!r}")
            if differs_from is not None and label == differs_from:
                raise GuiStepFailed(f"label is still {label!r}")
            out["label"] = label
            return how, f"label is {label!r}"

        step = self._step("expect label", aid, "id", run, wait_after=False)
        return step, out["label"]

    def label_of(self, aid: str) -> str:
        ctrl, _ = self._find(aid, None, None)
        return ctrl.window_text()

    def skip(self, action: str, target: str, reason: str) -> Step:
        """Log a step that was deliberately not run, so the report shows the gap."""
        step = Step(len(self.steps) + 1, action, target, "-", True, f"skipped: {reason}")
        self.steps.append(step)
        return step

    def has(self, aid: str) -> bool:
        """True when a control with this id is in the window right now. Not logged as a step."""
        try:
            return self._fast_find(aid, None, None) is not None
        except Exception:  # noqa: BLE001 - treat a failed lookup as absent
            return False

    def expect_ids(self, wanted: list[str]) -> Step:
        """Every id in `wanted` is present in the window's UI Automation tree right now."""

        def run():
            present = {d.element_info.automation_id for d in self.win.descendants()}
            missing = [w for w in wanted if w not in present]
            if missing:
                raise GuiStepFailed(f"not in the tree: {', '.join(missing)}")
            return "id", f"all {len(wanted)} ids present"

        return self._step("expect ids", ", ".join(wanted), "id", run, wait_after=False)

    def press(self, keys: str) -> Step:
        def run():
            from pywinauto.keyboard import send_keys

            self._front()
            send_keys(keys)
            return "-", f"sent {keys}"

        return self._step("keys", keys, "-", run)

    # ------------------------------------------------------------------ output

    def write_report(self, title: str, note: str = "") -> None:
        (self.run_dir / "steps.json").write_text(
            json.dumps([asdict(s) for s in self.steps], indent=1), encoding="utf-8"
        )
        (self.run_dir / "gui-report.md").write_text(
            steps_markdown(title, self.steps, note), encoding="utf-8"
        )
