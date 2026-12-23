# HelmetGauge

A helmet drive planner for the IIT Madras Road Safety Hackathon 2027 (Theme 2, solo entry).
Entry closes 26 Dec 2026, 23:59 IST. Aim to be ready by 18:00.

**Find** the helmet-wearing rate by place, for drivers and passengers, with an error range.
**Act**: suggest where the next drive goes. **Prove**: say if helmet use really rose, or if it is too early to tell.

- `src/helmetgauge/` the tool, `research/` numbered scripts behind every number, `docs/` idea, plan, data, results
- `submission/` files to hand in, `local/` big data and models (never committed)
- Setup: `uv sync` (planner only) or `uv sync --extra vision --extra train`. Run: `uv run helmetgauge demo`. Tests: `uv run pytest`

Let results steer the design. The few things that do not bend:
- Only quote numbers a script here produced. Write pass marks in `docs/TEST-PLAN.md` before a final test, and report fails as fails.
- Never quote a new score on the 100 images from the first study. Use fresh ones.
- It counts, it does not fine. It misses some riders without helmets.
- Made-up places and before/after stories are labelled as examples.
- Keep the repo private, and keep emails, machine details and secrets out, until the user says otherwise.
- Write for the user in short, simple language.

- `docs/PITCH-FACTS.md` holds the numbers that are safe to quote. Run `research/67_pitch_facts.py` after new data or tests.

Commits: commit often, one small step each, and push to GitHub (private: aryankalra404/helmetgauge) after each one. One-line messages in natural words, starting with `feat:`, `fix:`, `docs:`, `test:` or `chore:`. No "authored by Claude" line.
