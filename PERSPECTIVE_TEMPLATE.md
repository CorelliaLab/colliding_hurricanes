# The Open Perspective: a template

*A proposal and template for sharing early-stage research ideas as runnable, buildable, agent-ready packages. It's modeled on [Slugbot](https://corellialab.github.io/slugbot/).*

---

## Why this format

Most research ideas die on the shelf. An idea is too early for a paper, too speculative for a grant, and too much work to prototype alone. So it never leaves a notebook.

That economics has changed. With an AI collaborator, one person can take a shelved idea in an afternoon or a weekend and turn it into:
- working simulations,
- a parameter sweep,
- a buildable hardware or software starting point,
- a short written argument.

An **Open Perspective** packages that work so the next person, or their AI agent, can pick it up and keep going.

It is **not a preprint**. It makes no claim of novelty or completeness. Its job is to **inspire and hand off**:

| A preprint says | An Open Perspective says |
| --- | --- |
| "We show that…" | "Here's what we tried, what happened, and where it broke." |
| Related work defends novelty | Related work sparks imagination |
| Code is supplementary | Code, sims and build files *are* the contribution |
| Written for reviewers | Written for builders and their agents |
| AI use goes unstated or in a footnote | AI's role is credited plainly and specifically |

---

## Deliverables checklist

A complete Open Perspective has seven parts. Each one is useful on its own.

- [ ] **1. Interactive simulations or demos.** Single-file HTML with no build step and live parameter sliders. One file per milestone (v1, v2, v3, …).
- [ ] **2. Experiments.** A headless harness that runs the *same code* as the demos, sweeps that produce numbers, and scripts that regenerate every figure.
- [ ] **3. Short paper (6–10 pages).** Minimal, honest, readable in one sitting. It has a BibTeX file and a deterministic reference checker.
- [ ] **4. Build starting point.** A design doc, BOM, diagrams and pin tables. Enough to order parts and start, not a finished product.
- [ ] **5. Project page, video and GIFs.** A clean one-page site, a video of about a minute rendered from the sims, and one looping GIF per video segment for social posts and READMEs.
- [ ] **6. Agent brief (`AGENTS.md`).** Written so the whole repo can be handed to an AI coding agent as its preprompt.
- [ ] **7. Review guide (`HOW_TO_REVIEW.md`).** Optional advice that makes autonomous review easy: a claim-to-source map, review tracks, known soft spots and a reporting format.

---

## Repo layout

```
<project>/
├── README.md               # one-screen overview, repo map, credits
├── AGENTS.md               # the brief for AI agents (and humans)
├── HOW_TO_REVIEW.md        # optional guide for reviewers (agents or humans)
├── LICENSE                 # MIT (code)
├── LICENSE-DOCS.md         # CC BY 4.0 (paper, docs, figures, media)
├── CITATION.cff
├── sims/                   # v1.html, v2.html, ... (single-file, no deps)
├── experiments/
│   ├── harness.*           # loads the sims' own code headlessly, seeded RNG
│   ├── run_sweeps.*        # writes results/*.json
│   ├── plot.py             # results → paper/figures/*.png
│   └── make_video.py       # recorded frames → media/<project>.mp4 (+ section GIFs)
├── paper/
│   ├── <project>.tex
│   ├── refs.bib
│   ├── tools/check_refs.py # offline + --online (DOI handle API / URL HEAD)
│   └── figures/
├── hardware/               # DESIGN.md, bom.csv, img/
├── media/                  # video, poster frame
│   ├── gifs/               # one GIF per video segment (no title cards)
│   └── inspiration/        # original sketches/slides (PDF + slide images)
├── site/index.html         # project page
└── .github/workflows/      # pages.yml (deploy), refs.yml (reference check)
```

---

## The paper

**Length:** 6–10 pages plus appendices. Single column, generous margins.

**Title pattern:** *Name: A [one-line mechanism] That [one-line behavior]*

### Outline

1. **Abstract (~200 words).** Cover the inspiration, the question, the approach, the one or two most interesting findings, and what's released. End with: *"This is a perspective, not a result."*
2. **Introduction.** Tell the origin story honestly, including how long the idea sat on the shelf and why. Name what sparked it (a video, a paper, a demo) in a sentence or two, cited and clearly labeled as *inspiration, not part of this work*. Then list the contributions as *artifacts*, not claims.
3. **Related work to spark ideas.** Use a few short paragraphs titled *"Here are some related works that might spark your imagination."* Pick work that is fun to read alongside this one. Every reference must be verified to exist.
4. **The core mechanism.** Give the minimal rules or model, with one equation and one diagram.
   - For any non-obvious algorithm (Slugbot's was decentralized map building), add a short **"How it works"** subsection. Open with a plain-language paragraph, then give the math *exactly as the code implements it*, name the code function it maps to, and explain where the errors come from. A back-of-envelope estimate that you then check against a sweep is worth more than a page of derivation.
5. **What emerged.** Describe the behavior in simulation, with one or two figures from the sweeps.
6. **Lessons from building it.** Describe what failed first and how each failure was fixed. This is often the most useful section for the next person.
7. **Extensions.** Cover each later version (v2, v3, …), each in a short section.
8. **A buildable starting point.** Summarize the hardware or software, with cost and the key risks.
9. **Limitations and open questions.** Be explicit. Number the open questions so they can be cited and claimed.
10. **Conclusion.** One paragraph.
11. **Note on AI collaboration.** Say who did what, in plain words. See the next section.
12. **Acknowledgments.** If the idea started in a lab or course, a short line with a citation belongs here. Keep it low-key unless the author wants it up front; the author decides how prominent it is.
13. **Appendices.** Default parameters, and how to use the repo with an agent.

### Honesty rules

- The sims are toy models. Report what they show and where they break.
- Every number in the text comes from a script in `experiments/`.
- No hand-edited figures.
- Mark human-only information as `TODO(author)` until a human fills it. Never invent names, affiliations or results.
- Say which references you actually used. If you find closely related work *after* building something, cite it as related and say so ("we wrote this from first principles; it is a cousin of…").
- If a number came from a one-off measurement rather than a script, say so in `HOW_TO_REVIEW.md` as a soft spot, then script it.

---

## Crediting AI collaboration

### Author block

Put affiliations and contact in title-page footnotes, not under the names. If the author is not writing on behalf of an institution, say **independent researcher**, and make the repo's issues page the contact point instead of a personal email. Questions then land where everyone (and every agent) can see and answer them.

```latex
\author{%
  Your Name\thanks{Independent researcher. Contact: open an issue at
    \url{https://github.com/<org>/<repo>/issues}.}
  \qquad
  Claude Opus 5.5\thanks{Anthropic. AI collaborator: implementation, medium
    reasoning effort (simulations, sweeps, hardware design, figures, video,
    drafting, site).}
}
```

Mirror it on the project page (`Name* · Claude Opus 5.5†`, with the two footnotes under the byline and "open an issue" linking to the issues page), and set `affiliation: "Independent researcher"` in `CITATION.cff`. Make sure issues are enabled on the repo.

### Crediting the AI

Credit the AI as a named collaborator, with the model, the effort setting and the role:

> **Claude Opus 5.5** (Anthropic): AI collaborator; implementation, medium reasoning effort.

In the paper's *Note on AI collaboration*, state:
- **Human:** the idea, the direction, judgments on behavior, and the decisions.
- **AI:** the implementation (sims, sweeps, design docs, figures, drafting, site).
- **How:** for example, "in one afternoon of conversation".
- **Why it matters:** cheap prototyping changes which ideas are worth sharing.

Mirror the same credit in `README.md`, `CITATION.cff`, the project page and the video's end card. Commits can carry `Co-Authored-By` trailers.

---

## References: deterministic checking

- Keep every citation in `refs.bib`, and give every entry a DOI or URL.
- `check_refs.py` (offline) checks that:
  - every `\cite` key exists,
  - there are no duplicates,
  - required fields are present,
  - every DOI and URL is well formed,
  - there are no unused entries.
- `check_refs.py --online` checks that every DOI resolves in the doi.org handle registry and every URL answers.
- CI runs both on every push. Many publishers block bots, so check DOIs against the registry, not publisher pages.

---

## The project page

The model is a clean, single-scroll project page in the style of Disney Research.

1. Kicker with the full release date ("Perspective · Month DD, YYYY"), title, a one-line tagline
2. Authors, including the AI collaborator credit, with the footnotes under the byline
3. Buttons: **Paper (PDF) · Video · Simulations · Inspirations · Code & build docs** (the code button links to the GitHub repo)
4. A hero teaser figure with a caption
5. Abstract
6. Video, with a poster frame
7. **Try it in your browser:** sim cards in *reverse* order, with the latest version featured and an explicit "Run →" call to action
8. What we found (2–3 figures)
9. Build one (cost, diagrams, link to `hardware/`)
10. Use it with your AI agent (clone command and a one-line prompt)
11. **Inspirations:** where the idea came from, clearly labeled as *not* this project's work. Embed the inspiring video, link the inspiring papers as cards, and show the original sketches or slides in a swipeable viewer with a PDF download. Credit third-party images in the caption.
12. Related work to spark ideas (a short paragraph)
13. A note on how this was made (one or two plain sentences on the origin, then who did what)
14. Citation (BibTeX with a copy button)
15. Footer: licenses, plus a link to the project page that inspired the style

**Style:** a calm palette (warm off-white, slate ink, one or two muted accents). Serif body text, sans-serif UI. Mobile-first. No frameworks.

---

## The video (about 60–90 s)

- Render it directly from the sims, using recorded frames. Don't screen-record.
- Structure:
  1. Title card
  2. Two to four numbered segments, one idea each, with a short caption
  3. End card with credits and the URL
- 1280×720, 30 fps, H.264, `-movflags +faststart`. Aim for under 10 MB so it can live in the repo and on Pages.

## Section GIFs

Cut one looping GIF per numbered video segment, **without the title or chapter cards**. GIFs autoplay where video doesn't: in READMEs, issue threads, slides, and as the media on each reply in a social thread (the full video goes on the main post).

- **Cut from the finished video by time**, not by re-rendering, so the GIFs always match it. Record the segment start/end times next to the video script.
- **Speed:** keep short segments at 1×. Speed long ones up (2× worked for a 36 s life cycle) so each GIF stays under about 20 s.
- **Hold the last frame** for 2–3 s when the segment ends on something to read (a map, a result), so the loop doesn't snap away from it.
- **Size:** 640 px wide, 15 fps, a 96-color palette. That kept Slugbot's three GIFs between 0.6 and 4.2 MB, well under X's 15 MB GIF limit.
- **Name them by segment:** `media/gifs/1-<segment-title>.gif`, `2-…`, `3-…`.

```bash
# name, start, end (seconds in the video), speed-up factor
gif() {
  f="setpts=PTS/$4,fps=15,scale=640:-1:flags=lanczos"   # add ,tpad=stop_mode=clone:stop_duration=2.5 to hold the last frame
  ffmpeg -v error -y -ss $2 -to $3 -i media/<project>.mp4 -vf "$f,palettegen=max_colors=96:stats_mode=diff" /tmp/pal.png
  ffmpeg -v error -y -ss $2 -to $3 -i media/<project>.mp4 -i /tmp/pal.png \
    -lavfi "$f [x]; [x][1:v] paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" -loop 0 media/gifs/$1.gif
}
gif 1-touch-rules-make-a-slug 5.2 18.2 1
```

Check a first and last frame of each GIF before posting. A cut that starts on a fading chapter card is the most common mistake.

---

## `AGENTS.md`: the handoff brief

This is what makes the project a *preprompt*. Sections:

1. **The idea in one paragraph**
2. **Repo map:** a table of paths, what each is, and notes
3. **The rules or model:** numbered and precise, with parameter names matching the code
4. **House rules:** no build step for sims; the harness runs the sims' own code; figures come from scripts; references must pass the checker; be honest about results; use `TODO(author)` placeholders; keep credit accurate
5. **Open questions:** numbered, and the same list as in the paper
6. **Suggested first tasks:** three to five concrete tasks an agent could start today

---

## `HOW_TO_REVIEW.md`: the review guide

Optional advice, so a reviewing agent can follow it or ignore it. It should make autonomous review fast:

1. **Orient in ten minutes:** a reading order and one thing to run.
2. **Review tracks**, each independent, with what to check, how, and what a problem looks like:
   - claims vs. evidence, with a table mapping every number and figure to its script and results file
   - reproduction commands
   - paper ↔ code, with a table mapping each equation to its function
   - simulation stress tests (and "does it cheat?" checks for decentralized claims)
   - hardware (BOM totals, pin conflicts, power budget)
   - whether each reference supports the sentence it's attached to
   - honesty and credit consistency
   - hand-off quality (could a fresh agent start without asking?)
3. **Known soft spots:** the honest weak points, listed up front.
4. **Reporting format:** one finding per item with severity, location, claim, evidence and a suggested fix.
5. **Please don't:** touch `TODO(author)` or credit fields, hand-edit results, or fork the logic.

---

## Licensing

- **Code:** MIT
- **Paper, docs, figures, media:** CC BY 4.0
- **IP:** confirm the idea is yours to release. For example, check undergraduate or lab policies. Cite the originating lab when appropriate.
- **Third-party material:** inspirations you embed or show (videos, figures, product photos in old slides) stay their creators'. Prefer embeds and links, and credit anything you host.

---

## Suggested workflow (one human with an AI collaborator)

| Phase | Output | Human role |
| --- | --- | --- |
| 1. Pitch | Old notes or a sketch, plus "what do you think?" | Bring the idea |
| 2. Sim v1 | The core mechanism, tuned until it looks right | Judge the behavior and steer |
| 3. Sim v2…vN | Each extension in its own file | Decide the scope |
| 4. Build doc | Architecture, BOM, diagrams | Pick the platform and constraints |
| 5. Experiments | Harness, sweeps, figures | Pick the questions worth measuring |
| 6. Paper | Draft, references, checker | Origin story, approve the claims |
| 7. Package | Repo, site, video, section GIFs, `AGENTS.md`, CI | Names, affiliations, release |
| 8. Inspirations | Origin slides, inspiring links, credit | Say what sparked it and how prominent each credit should be |
| 9. Review guide | `HOW_TO_REVIEW.md` with claim and code maps | Decide what counts as a soft spot |

---

## Release checklist

- [ ] All sims open by double-clicking and run on a phone
- [ ] `run_sweeps` and `plot.py` regenerate every figure
- [ ] `check_refs.py --online` passes in CI
- [ ] No `TODO(author)` remains, or the ones that remain are intentional
- [ ] The AI credit is consistent in the paper, README, CITATION.cff, site and video
- [ ] The release date (month, day, year) appears on the project page, in the paper's first-page footer and in the BibTeX; the page's code button and the paper footer link to the repo
- [ ] Author footnotes give affiliation (or "Independent researcher") and point contact to the repo's issues page, and issues are enabled
- [ ] The Pages deploy succeeded, and the site has been checked on a phone
- [ ] One GIF per video segment exists, with no title cards, each under 15 MB and spot-checked at its first and last frames
- [ ] `AGENTS.md` open questions match the paper
- [ ] `HOW_TO_REVIEW.md` tables match the current figure, equation and section numbers
- [ ] Inspirations are credited and clearly separated from the project's own work
- [ ] The licenses are present

---

## Proposal: make this a series

Open Perspectives could become a lightweight, recurring format, for a lab, a community or a venue:

- **Low bar to submit:** an idea plus the seven deliverables above. No novelty requirement.
- **High bar on honesty:** reproducible figures, verified references, explicit limits, transparent AI credit.
- **Measured by pickup, not citations:** forks, builds and follow-on perspectives that cite and extend earlier ones.
- **Index page:** one site listing every perspective, its open questions, and who has claimed which.

The goal is to get more good ideas off the shelf and into other people's hands, with the work shown and the credit honest.

---

*Template derived from Slugbot (Von Simmons and Claude Opus 5.5, 2026). CC BY 4.0.*
