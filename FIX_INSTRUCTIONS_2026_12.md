# December 2026 playoff + scheduled-pull repair

## What was wrong

- The `src.normalize.pair_matchups` function rejected a Sleeper `matchup_id: null` with `NormalizationError: Matchup record is missing a valid integer matchup_id`.
- Both leagues' stored Week 14 final snapshots report `league.settings.playoff_week_start = 15`. Week 15 (Thursday, December 17, 2026) is the start of fantasy playoffs. Byes and unpaired/eliminated rosters can lack a head-to-head matchup.
- Baseline, Sunday, and final snapshot builders also assumed **every** roster had an opponent, causing additional failures even if normalization were fixed.
- Scheduled GitHub Actions are best-effort; they can start late or occasionally be dropped, and runs started after the original 1:00 PM Central cutoff would silently do nothing.

## Repair behavior

1. An explicit `matchup_id: null` is accepted as an **unpaired roster**, not a game or fabricated opponent. It is still included in the weekly team/player/score snapshots, with `matchup_id: null`, `opponent_roster_id: null` and a warning. Missing/malformed IDs and true one-team matchups still raise errors.
2. Playoff captures retain all source roster records. Only actual two-roster matchups are included in `matchups`.
3. Archived Sleeper `playoff_week_start` caps *regular-season standings/luck* at Week 14; playoff final scores remain available for the donut pool and other playoff uses.
4. Each Monday, Tuesday and Thursday stage gets five staggered Central-time cron attempts. Thursday's baseline and Monday's recap windows now remain open through **2:15 PM Central**, allowing GitHub schedule delays to recover. Immutable snapshots are not overwritten by retries.
5. Scheduled runs that **start after** a configured capture window fail visibly rather than silently reporting green. Manual `auto` runs outside a window still skip safely.

GitHub scheduling is **not** a hard timing guarantee. For a true guaranteed-time service, use an external scheduler to dispatch the workflow and independently monitor completion.

## Installation (recommended: patch ZIP)

These are the replacement paths included in `fantasy-2026-fix-files.zip`:

- `.github/workflows/weekly-fantasy.yml`
- `automation_schedule.json`
- `fantasy.py`
- `src/normalize.py`
- `src/baseline.py`
- `src/sunday.py`
- `src/final.py`
- `src/orchestration.py`
- `src/season_orchestration.py`
- `tests/test_normalize.py`
- `tests/test_baseline.py`
- `tests/test_sunday.py`
- `tests/test_final.py`
- `tests/test_season_analytics.py`
- `tests/test_orchestration.py`
- `tests/test_schedule.py`
- `FIX_INSTRUCTIONS_2026_12.md`

Unzip the patch **inside the existing repository directory**, preserving relative paths. In GitHub Codespaces / terminal, then run:

```bash
python -m pytest -q

git status --short
git add .github/workflows/weekly-fantasy.yml automation_schedule.json fantasy.py \
  src/normalize.py src/baseline.py src/sunday.py src/final.py \
  src/orchestration.py src/season_orchestration.py \
  tests/test_normalize.py tests/test_baseline.py tests/test_sunday.py \
  tests/test_final.py tests/test_season_analytics.py \
  tests/test_orchestration.py tests/test_schedule.py FIX_INSTRUCTIONS_2026_12.md

git commit -m "Handle playoff byes and improve weekly pull reliability"
git push origin main
```

The **full-repo ZIP** is also provided for convenience, but **prefer the patch** if the GitHub repository has newer changes than the uploaded ZIP. The full ZIP does not include `.git`, virtual environments, or test caches; the user's existing historical snapshots are retained from the uploaded version.

## Week 15 (December 17, 2026): catch up manually if necessary

The old Thursday baseline window closes at 1:00 PM Central. This patch extends the window to 2:15 PM Central, but the last automatic Thursday backup slot is 1:37 PM; pushing later cannot rerun a time slot that has already passed.

Go to **GitHub > Actions > Weekly Fantasy Automation > Run workflow** on branch **main** and choose:

- `stage=baseline`
- `week=15`
- `check_only=false`
- `recovery=false` if still within the **new** 11:30 AM–2:15 PM Central window; otherwise `recovery=true`.

**Important:** `recovery=true` captures *current* Sleeper data and marks the result as a reconstruction; it is **not** a true as-of-Thursday baseline. Do not present reconstructed projections as original pre-game predictions. The stage will not overwrite official snapshots that already exist.

Upcoming normal automatic runs after installation: **Monday, December 21, 2026** (Week 15 Sunday/MNF checkpoint), and **Tuesday, December 22, 2026** (Week 15 final). Both depend on the Week 15 baseline being present. Avoid manually running future stages prematurely.

Also check the workflow is **enabled** under Actions and that these changes are on the **default/main branch**. GitHub only dispatches scheduled workflows from the default branch; in public repositories inactivity can disable scheduled workflows.

## Verification performed

- `python -m pytest -q` => 307 tests passed (298 existing + 9 regression tests).
- Postseason scenarios: null matchup IDs in baseline/Sunday/final, mixed paired/unpaired matchups, malformed/missing IDs, and missed schedule windows.
- `python fantasy.py analytics --through-week 18 --skip-live-inputs --check-only` completed successfully and capped archived regular-season analytics at Week 14.
- **Not verified**: a live Week 15 Sleeper HTTP pull or an actual GitHub Actions run, because the environment cannot reach the Sleeper API or push to the GitHub repository. Deploying and running on `main` is still necessary.
