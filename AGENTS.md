# Project rules

Read `00_GUI_CHO_CODING_AGENT.md` and the project skill before changing code.

- Keep the Vietnamese name “Dấu ấn 1954 — Đánh và Đàm”. Preserve “Lục Địa” as the fourth difficulty label.
- Preserve 5 groups (ids 1, 2, 3, 5, 6 — the owner removed group 4), 8 active match questions, 24 author questions, scoring 1/2/3/4 and a 15-second server deadline that starts only when the host presses “Begin” after the question is projected.
- Phones are buzzer-only: never render questions or options there, and the team API accepts only “buzz”. The buzz phase has no time limit; the host picks levels and locks answers on behalf of teams.
- Serialize game commands and persist before publishing. Reject stale round commands and repeated answers.
- Rank with the full tuple including unique public priority tickets. Never claim integer scores cannot tie.
- Keep historical answers traceable to `docs/NGUON_VA_DOI_CHIEU.md`; preserve the “according to this textbook” qualification where present.
- Use the supplied cream/red/olive illustration assets; keep layouts readable and dignified. Do not replace assets with generic neon game UI.
- Keep one process/worker; SQLite lives on the temporary filesystem (Render Free — losing sessions, scores and progress on restart/redeploy/sleep is accepted by the owner; a running process must still read/write SQLite correctly across page refreshes). Do not deploy this backend to static hosting. No paid resources, external databases, or keep-awake pingers.
- Use the GitHub PAT already provisioned to the receiving agent; never print it or commit secrets. Create a new repository, do not overwrite an existing one.
- Run meaningful tests and inspect phone/projector views before shipping. Clearly separate local verification from deployed verification.
