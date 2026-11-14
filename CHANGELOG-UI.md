# CHANGELOG-UI — Đường lên đỉnh 12/2

## Code map (before UI modifications)
- `static/index.html`: shared HTML shell, header, stylesheet and script links.
- `static/style.css`, `static/fonts.css`: projector, team phone and host styling; fonts are already self-hosted.
- `static/app.js`: UI templates and DOM rendering: `screenView` / `lobby` / `topicBoard` / `stairsView` / `questionView` / `revealView` / `podiumView`, `phoneView`, `adminView`. It also contains action handlers and SSE connection logic, **which are out of scope**.
- `preview/index.html`: generated snapshot of front-end via `tools/build_preview.py`; `preview/pv.js` supplies mock game states.
- `app/main.py`, `app/engine.py`: auth, FastAPI actions, SQLite, arbitration, timer, SSE; unchanged for this UI task.
- `data/config.json`, `data/questions.json`: live teams, rules and question bank; unchanged.
- `render.yaml`: live deployment from main; unchanged.
- `tests/test_engine.py`, `tests/test_api.py`, `tests/smoke_real_server.py`: existing tests; no gameplay changes planned.

## Baseline status
- Based on main commit `799e24530cb4068b0a94cc5e696c9ce7bea2d0cb`.
- Existing GitHub Actions run 43539540511 is **red** before this UI work: 34 tests passed, one new test `test_idle_timer_check_does_not_mutate_game` failed because the fixture already starts the game and the test calls `e.start()` again. This is a baseline **test defect**, not an observed engine defect. Must not claim all tests pass until corrected/reverified.
- The source reference is `duong-len-dinh-12-2-thiet-ke.html` supplied by the owner. Never copy its fake QR codes, sample questions, or mock click actions into the live app.

## Work log
- Created `ui-upgrade-12-2` for reversible, isolated UI work; main will remain unchanged until QA acceptance.
- Before/after Chromium coverage and a 4-phone end-to-end game are **not yet verified**. No release claim before those checks pass.

## Found but not touched
- Baseline GitHub test failure noted above.
- Reference preview's "Thứ tự bấm" timings and "Khóa" example are visual mockups; current backend snapshot has one authoritative winner (not a complete timing queue). Do not manufacture timings or a new lock state.

## Known issues / needs owner decision
- The design prompt asks for used topic desaturation, but the already-fixed game allows reselecting used topics. Used topics must stay visibly selectable; only exhausted topics should appear disabled.
- GitHub connection provides branch commits; creation of a repository tag may be unavailable.

## Host checklist — 15/11/2026
1. Open Render `/healthz` and `/screen` 5–10 minutes before the classroom activity.
2. Open `/host`, confirm the MC session and all four phone connections.
3. Test one buzzer round, check the winning team is correct.
4. Make the projector fullscreen with the existing K key.
5. Export state from `/host` before the event as a backup.
