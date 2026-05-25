# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "marimo",
#   "skillspec-core",
#   "skillspec-runners==0.0.1",
#   "skillspec-cli",
# ]
#
# [tool.uv.sources]
# skillspec-core = { path = "../packages/skillspec-core", editable = true }
# skillspec-runners = { path = "../packages/skillspec-runners", editable = true }
# skillspec-cli = { path = "../packages/skillspec-cli", editable = true }
# ///

import marimo

__generated_with = "0.23.8"
app = marimo.App(width="medium", app_title="PixlPal skill demo")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _():
    from pathlib import Path

    EXAMPLES_ROOT = Path(__file__).parent
    return (EXAMPLES_ROOT,)


@app.cell
def _():
    from skillspec.builder import SkillsProviderBuilder
    from skillspec_runners import SubprocessRunner

    return SkillsProviderBuilder, SubprocessRunner


@app.cell
def _(EXAMPLES_ROOT, SkillsProviderBuilder, SubprocessRunner):
    provider = (
        SkillsProviderBuilder()
        .add_file_source(EXAMPLES_ROOT, script_runner=SubprocessRunner())
        .build()
    )
    return (provider,)


@app.cell
def _(mo):
    get_pal_id, set_pal_id = mo.state("")
    return get_pal_id, set_pal_id


@app.cell
def _(mo):
    mo.md("""
    # PixlPal skill demo 🤖✨

    An interactive walkthrough of the `pixlpal` skill using the skillspec
    progressive-disclosure API. The PixlPal server must be running at
    `http://localhost:8000` for the script cells to work.

    ```bash
    # In the text2emoji repo:
    uv run uvicorn app.server:app --reload
    ```
    """)
    return


@app.cell
def _(mo):
    mo.md("""
    ## Stage 1 — Discovery
    """)
    return


@app.cell
async def _(mo, provider):
    _summaries = await provider.list_skills()
    mo.md(
        f"""
        `list_skills()` returns lightweight projections — name and description only.
        No content, no resources, no scripts loaded yet.

        {mo.ui.table([{"name": s.name, "description": s.description} for s in _summaries])}
        """
    )
    return


@app.cell
def _(mo):
    mo.md("""
    ## Stage 2 — Activation
    """)
    return


@app.cell
async def _(mo, provider):
    _skill = await provider.load_skill("pixlpal")
    _fm = _skill.frontmatter

    mo.md(
        f"""
        `load_skill("pixlpal")` returns the full `Skill` object.

        | Field | Value |
        |---|---|
        | name | `{_fm.name}` |
        | version | `{_fm.version}` |
        | license | `{_fm.license}` |
        | resources | {[r.name for r in _skill.resources]} |
        | scripts | {[s.name for s in _skill.scripts]} |
        | origin | `{_skill.origin}` |
        """
    )
    return


@app.cell
async def _(mo, provider):
    _skill = await provider.load_skill("pixlpal")
    mo.md(
        f"""
        ### Skill content (what an agent reads)

        ---

        {_skill.content}
        """
    )
    return


@app.cell
def _(mo):
    mo.md("""
    ## Stage 3a — Resources
    """)
    return


@app.cell
async def _(mo, provider):
    _skill = await provider.load_skill("pixlpal")
    resource_picker = mo.ui.dropdown(
        options=[r.name for r in _skill.resources],
        label="Pick a reference to read",
    )
    return (resource_picker,)


@app.cell
def _(mo, resource_picker):
    mo.hstack([resource_picker], justify="start")
    return


@app.cell
async def _(mo, provider, resource_picker):
    mo.stop(not resource_picker.value, mo.callout(mo.md("Select a reference above."), kind="info"))
    _content = await provider.read_resource("pixlpal", resource_picker.value)
    mo.md(
        f"""
        **`read_resource("pixlpal", "{resource_picker.value}")`**
        — type: `{_content.type}`, mime: `{_content.mime_type}`

        ---

        {_content.text}
        """
    )
    return


@app.cell
def _(mo):
    mo.md("""
    ## Stage 3b — Scripts
    """)
    return


@app.cell
def _(mo):
    mo.md("""
    ### `health_check` — is the API alive?
    """)
    return


@app.cell
def _(mo):
    health_btn = mo.ui.button(label="Check health", kind="success")
    return (health_btn,)


@app.cell
def _(health_btn, mo):
    mo.hstack([health_btn], justify="start")
    return


@app.cell
async def _(health_btn, mo, provider):
    mo.stop(
        health_btn.value == 0,
        mo.callout(mo.md("Click **Check health** to ping the API."), kind="info"),
    )
    try:
        _result = await provider.run_script("pixlpal", "health_check", {})
        mo.callout(
            mo.md(
                f"**API is alive** — status: `{_result.get('status')}`, version: `{_result.get('version')}`"
            ),
            kind="success",
        )
    except Exception as _e:
        mo.callout(
            mo.md(
                f"**API unreachable** — {_e}\n\nStart the server: `uv run uvicorn app.server:app --reload`"
            ),
            kind="danger",
        )
    return


@app.cell
def _(mo):
    mo.md("""
    ### `create_pal` — spawn a companion
    """)
    return


@app.cell
def _(mo):
    alias_input = mo.ui.text(
        value="Zara",
        label="Alias",
        full_width=False,
    )
    traits_input = mo.ui.text(
        value="curious, warm, a little chaotic",
        label="Traits (comma-separated)",
        full_width=True,
    )
    mode_input = mo.ui.dropdown(
        options=["playful", "witty"],
        value="playful",
        label="Personality mode",
    )
    create_btn = mo.ui.button(label="Create PixlPal ✨", kind="success")
    return alias_input, create_btn, mode_input, traits_input


@app.cell
def _(alias_input, create_btn, mo, mode_input, traits_input):
    mo.vstack(
        [
            mo.hstack([alias_input, mode_input], justify="start", gap=2),
            traits_input,
            mo.hstack([create_btn], justify="start"),
        ]
    )
    return


@app.cell
async def _(
    alias_input,
    create_btn,
    mo,
    mode_input,
    provider,
    set_pal_id,
    traits_input,
):
    mo.stop(
        create_btn.value == 0,
        mo.callout(mo.md("Fill in the form above and click **Create PixlPal**."), kind="info"),
    )
    mo.stop(
        not alias_input.value.strip(),
        mo.callout(mo.md("Alias is required."), kind="warn"),
    )

    _traits = [t.strip() for t in traits_input.value.split(",") if t.strip()]
    _args = {
        "alias": alias_input.value.strip(),
        "traits": _traits,
        "personality_mode": mode_input.value,
    }

    try:
        _pal = await provider.run_script("pixlpal", "create_pal", _args)
        set_pal_id(_pal["id"])
        mo.callout(
            mo.vstack(
                [
                    mo.md(f"**Created `{_pal['alias']}`** 🎉"),
                    mo.ui.table(
                        [
                            {
                                "id": _pal["id"],
                                "alias": _pal["alias"],
                                "traits": ", ".join(_pal["traits"]),
                                "mode": _pal["personality_mode"],
                                "tokens": _pal["token_count"],
                            }
                        ]
                    ),
                    mo.md("ID auto-populated in the cells below ↓"),
                ]
            ),
            kind="success",
        )
    except Exception as _e:
        mo.callout(mo.md(f"**Error** — {_e}"), kind="danger")
    return


@app.cell
def _(mo):
    mo.md("""
    ### `chat` — send a message
    """)
    return


@app.cell
def _(get_pal_id, mo):
    chat_pal_id = mo.ui.text(
        value=get_pal_id(),
        placeholder="paste pal ID here…",
        label="PixlPal ID",
        full_width=True,
    )
    chat_session_id = mo.ui.text(
        value="session-1",
        label="Session ID",
        full_width=False,
    )
    chat_message = mo.ui.text_area(
        placeholder="What's the most underrated food in the universe?",
        label="Message",
        full_width=True,
        rows=3,
    )
    chat_btn = mo.ui.button(label="Send 💬", kind="success")
    return chat_btn, chat_message, chat_pal_id, chat_session_id


@app.cell
def _(chat_btn, chat_message, chat_pal_id, chat_session_id, mo):
    mo.vstack(
        [
            mo.hstack([chat_pal_id, chat_session_id], justify="start", gap=2),
            chat_message,
            mo.hstack([chat_btn], justify="start"),
        ]
    )
    return


@app.cell
async def _(
    chat_btn,
    chat_message,
    chat_pal_id,
    chat_session_id,
    mo,
    provider,
):
    mo.stop(
        chat_btn.value == 0,
        mo.callout(
            mo.md("Enter a pal ID, session ID, and message, then click **Send**."), kind="info"
        ),
    )
    mo.stop(
        not chat_pal_id.value.strip(),
        mo.callout(mo.md("Create a pal first (or paste an existing pal ID above)."), kind="warn"),
    )
    mo.stop(
        not chat_message.value.strip(),
        mo.callout(mo.md("Message cannot be empty."), kind="warn"),
    )

    _args = {
        "pixlpal_id": chat_pal_id.value.strip(),
        "session_id": chat_session_id.value.strip() or "session-1",
        "message": chat_message.value.strip(),
    }

    try:
        _resp = await provider.run_script("pixlpal", "chat", _args)

        _mode_color = {
            "normal": "success",
            "bland": "warn",
            "break_character": "danger",
        }.get(_resp.get("response_mode", "normal"), "info")

        _class_icon = {
            "safe": "🟢",
            "mild": "🟡",
            "harmful": "🔴",
        }.get(_resp.get("classification", "safe"), "⚪")

        mo.vstack(
            [
                mo.callout(
                    mo.vstack(
                        [
                            mo.md(f"**{_resp.get('text_response', '')}**"),
                            mo.md(f"\n{_resp.get('emoji_translation', '')}"),
                        ]
                    ),
                    kind=_mode_color,
                ),
                mo.md(
                    f"{_class_icon} classification: `{_resp.get('classification')}` · "
                    f"response_mode: `{_resp.get('response_mode')}`"
                ),
            ]
        )
    except Exception as _e:
        mo.callout(mo.md(f"**Error** — {_e}"), kind="danger")
    return


@app.cell
def _(mo):
    mo.md("""
    ### `check_progress` — token count and next milestone
    """)
    return


@app.cell
def _(get_pal_id, mo):
    progress_pal_id = mo.ui.text(
        value=get_pal_id(),
        placeholder="paste pal ID here…",
        label="PixlPal ID",
        full_width=True,
    )
    progress_btn = mo.ui.button(label="Check progress 📈", kind="neutral")
    return progress_btn, progress_pal_id


@app.cell
def _(mo, progress_btn, progress_pal_id):
    mo.vstack(
        [
            progress_pal_id,
            mo.hstack([progress_btn], justify="start"),
        ]
    )
    return


@app.cell
async def _(mo, progress_btn, progress_pal_id, provider):
    mo.stop(
        progress_btn.value == 0,
        mo.callout(
            mo.md("Click **Check progress** to see token count and next unlock."), kind="info"
        ),
    )
    mo.stop(
        not progress_pal_id.value.strip(),
        mo.callout(mo.md("Paste a pal ID above first."), kind="warn"),
    )

    try:
        _prog = await provider.run_script(
            "pixlpal", "check_progress", {"pixlpal_id": progress_pal_id.value.strip()}
        )
        _milestones = [
            {"tokens needed": 1, "unlock": "Longer responses (500 → 1000 tokens)"},
            {"tokens needed": 3, "unlock": "Mood swing expression"},
            {"tokens needed": 5, "unlock": "Max responses (2000 tokens)"},
            {"tokens needed": 10, "unlock": "Witty personality mode"},
            {"tokens needed": 15, "unlock": "Trait discovery rolls"},
        ]
        mo.vstack(
            [
                mo.callout(
                    mo.vstack(
                        [
                            mo.md(f"**Tokens earned:** `{_prog.get('count', 0)}`"),
                            mo.md(
                                f"**Next unlock:** {_prog.get('next_unlock') or '🏆 All milestones unlocked!'}"
                                + (
                                    f" (at {_prog['next_threshold']} tokens)"
                                    if _prog.get("next_threshold")
                                    else ""
                                )
                            ),
                        ]
                    ),
                    kind="info",
                ),
                mo.md("**Progression milestones:**"),
                mo.ui.table(_milestones),
            ]
        )
    except Exception as _e:
        mo.callout(mo.md(f"**Error** — {_e}"), kind="danger")
    return


@app.cell
def _(mo):
    mo.md("""
    ### `get_pal` — inspect full state
    """)
    return


@app.cell
def _(get_pal_id, mo):
    state_pal_id = mo.ui.text(
        value=get_pal_id(),
        placeholder="paste pal ID here…",
        label="PixlPal ID",
        full_width=True,
    )
    state_btn = mo.ui.button(label="Fetch state 🔍", kind="neutral")
    return state_btn, state_pal_id


@app.cell
def _(mo, state_btn, state_pal_id):
    mo.vstack(
        [
            state_pal_id,
            mo.hstack([state_btn], justify="start"),
        ]
    )
    return


@app.cell
async def _(mo, provider, state_btn, state_pal_id):
    mo.stop(
        state_btn.value == 0,
        mo.callout(mo.md("Click **Fetch state** to inspect a PixlPal."), kind="info"),
    )
    mo.stop(
        not state_pal_id.value.strip(),
        mo.callout(mo.md("Paste a pal ID above first."), kind="warn"),
    )

    try:
        _pal = await provider.run_script(
            "pixlpal", "get_pal", {"pixlpal_id": state_pal_id.value.strip()}
        )
        mo.ui.table([{"field": k, "value": str(v)} for k, v in _pal.items()])
    except Exception as _e:
        mo.callout(mo.md(f"**Error** — {_e}"), kind="danger")
    return


if __name__ == "__main__":
    app.run()
