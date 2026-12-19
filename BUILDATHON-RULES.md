# Fireworks Ultra-fast Buildathon: rules and notes

Sources: https://ultra-fast-buildathon.fireworks.ai/ and /rules (read 2026-12-15, re-checked 2026-12-18).
Items marked PENDING were not yet published by the organizers; recheck the site.

## Our entry
- Track: Indie (solo). Model option: Nexus Auto (open + closed weight), coding agent: Claude Code.
- Build period: Mon 2026-12-14 to Sun 2026-12-20 23:59 PST.
- **Deadline (UPDATED 2026-12-18): Mon 2026-12-21 04:59 UTC (11:59 Vietnam time)** = Sun 12-20 8:59 PM PST. Submit from the HackerSquad dashboard ("I'm ready to submit" after adding Nexus proof).

## Hard rules
- Project must be NEW, started on or after Dec 14. Disclose and credit any prior work or third-party code.
- Must be built with Nexus (`nexus claude`, model "Nexus Auto"). Verified Nexus use is required for prize eligibility.
- Signing up or activating a plan is not enough. Organizers match the registered account's usage to the entry.
- Disclose material AI assistance. Be ready to explain the implementation.
- Fabricated usage, results, or contributions can disqualify the entry. Plagiarism and harassment too.
- No credentials, personal info, or confidential material in public repo, links, or demo.
- Only use code, models, libraries, datasets we have permission to use and share.
- Keep links accessible through judging. Keep a timestamped copy of the entry.
- Builder must be 18+, approved (done), and in a location where Nexus is permitted.

## Submission checklist
- [ ] Project overview: intended user, problem, approach, **max 180 characters**
- [ ] Public GitHub repo
- [ ] Demo video: problem, run it on screen with a real input, show one specific Nexus use. **A human must narrate (native language OK). AI voiceover = ineligible.**
- [ ] Builder/track info: contributors, track, coding agent, Nexus model option
- [ ] PRIVATE Nexus usage proof: TWO redacted screenshots from the registered account: (1) Analytics → Usage chart with total tokens and model names, (2) Savings with estimated savings and spend. Show build dates if visible. Plus a short note linking Nexus activity to this project
- [ ] Note on what was built during the event

Judging: criteria and weights PENDING. Official page says: Nexus use (required), originality, ambition, works end to end. Token count, spend, and savings earn no points.

## Schedule (Vietnam time, UTC+7)
- Tue 12-15 09:00: live kickoff on Discord
- Sat 12-19 00:00: midweek showcase and HackerSquad submission walkthrough
- Mon 12-21 11:59: submissions due (moved from 14:59)

## Ultra-fast challenges (optional)
Unlock an "Ultra-fast booster" (up to 8x faster generation, open-weight calls only). Claim needs a post link plus a screenshot. Reviews daily from 23:00 UTC for 4 hours. Not tied to judging. None released as of 2026-12-15.

## Nexus account notes
- Nexus Pass: 7 days of Nexus Pro (redeemed via personal link in the email). $8/month after, check for auto-renew.
- $40 credit applies only to people who already had a Nexus account. Unconfirmed whether we have it.
- Pro includes usage on Fireworks-run turns, no overage: turns pause until the window resets. Claude turns use our own Claude plan/key.
- Nexus accounts are separate from Fireworks Platform accounts (app.fireworks.ai). A Platform key carries no Nexus plan.
- App runtime API: base URL https://api.fireworks.ai/inference/v1, model "auto", key fw_... from Nexus settings. Docs say it bills open-model traffic to the Fireworks account. UNCONFIRMED whether it counts toward the Pro allowance. Test with a few small calls and compare Nexus usage vs Platform balance. Use a separate key for the app, not the CLI key.
- Never commit API keys or Claude Code settings files that hold them.
