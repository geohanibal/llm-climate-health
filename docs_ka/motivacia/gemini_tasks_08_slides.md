# Gemini task 08: review the meeting slides and speaking text (19 Nov 2026)

**Time limit: about 5 minutes. READ ONLY.** Do not edit, create or delete any file. Do not run git.
Do not use the web. Report only what you find in the files below.

## Files

1. `docs/thesis/supervisor_meetings/2026-11-19_presentation.pdf`: 10 slides (English)
2. `docs/thesis/supervisor_meetings/2026-11-19_speaking_EN.md`: what Sergi says per slide
3. For fact checks only (search, do not read fully):
   - `docs/thesis/entwurf/draft_motivation_requirements_en.tex` (quotes and page numbers)
   - `docs/thesis/THESIS_KNOWLEDGE_BASE.md` (project facts, numbers, sources)

Context: Sergi (bachelor student, English level B1) presents to his supervisor Thomas
(Uni Bremen) for about 10 minutes. The audience is an informatics professor.

## Check

1. **Clarity:** Is each slide bullet understandable without explanation? Are sentences in the
   speaking text short and simple (B1)? Flag hard words, long sentences and unclear abbreviations.
2. **Slide and text match:** Does the speaking text say the same as the slide? Is anything on a
   slide never explained, or said but missing on the slide?
3. **Facts and sources:** Check every number, quote and page number against the two fact files
   (e.g. 76 × 240 = 18,240, Suttirat p. 4 / p. 5, Boylan 262 / 54 / Sect. 3.3.2,
   Colón-González p. 8, Dasgupta quote, licences CC BY-IGO / CC BY 4.0, BPO § 6 (5)).
   For each: `confirmed in repo` / `differs` / `not found in repo`.
4. **Authentic voice:** Does anything sound unnatural, too polished, or not like a student
   speaking? Quote the phrase.
5. **Consistency:** slide numbers, question list (slide 9), dates in the plan (slide 7).
6. **Length:** count the words of the speaking text; at about 110 words per minute, how many
   minutes? Is it over 10 minutes?

## Output (in the chat, no file)

A table, most important first, at most 15 rows:

| Slide | Problem | Type (clarity / match / fact / voice / consistency) | Suggested fix (exact new wording) |

Then one line: `Speaking text: N words ≈ M minutes`.
If something is fine, do not list it.
