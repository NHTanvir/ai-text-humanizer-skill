---
name: ai-text-humanizer
description: Find and fix signs of AI writing in Markdown docs, READMEs and blog posts without losing facts. Runs an offline linter first, rewrites only the flagged prose, then compares numbers, dates, names, links and code with the original. Use when the user asks to humanize a text, to make it sound less like ChatGPT, or to clean up wordy or inflated writing.
---

# AI text humanizer

The goal is clear writing for human readers. It is not to get past AI detectors. If the user asks for that, say that this skill doesn't do it, and offer the clarity edit.

`TOOL` below is `scripts/ai_text_humanizer` in this skill's folder. It needs Python 3.11 or newer and nothing else.

## Steps

1. **Keep the original.** Copy the file to a temporary folder before you change it. The last step compares against this copy.

2. **Lint.**

   ```bash
   python3 TOOL lint FILE
   ```

   Exit code 0 means no findings, 1 means findings, 2 means the file could not be read.

3. **Read only the patterns that were found.**

   ```bash
   python3 TOOL patterns not-x-but-y ai-vocabulary
   ```

   Don't load all of [reference/patterns.md](reference/patterns.md) unless the user asks about the patterns.

4. **Rewrite the flagged sentences.** Follow the rules below.

5. **Check the facts.**

   ```bash
   python3 TOOL diff ORIGINAL FILE
   ```

   - `lost`: put the fact back, unless it was part of an empty sentence. Then tell the user that you dropped it.
   - `added`: remove it. You may not add a number, name, date or source that the original doesn't have.

6. **Lint again.** Go back to step 4 at most twice. A finding may stay if the sentence is right as it is, for example a quote. Say which ones you left and why.

7. **Report** in a few lines: what you changed, which facts changed, which findings are left.

## Rules for the rewrite

- Change prose only. Leave code, frontmatter, link targets, quotes and product names as they are.
- Keep the meaning, and keep words like "not", "only", "must" and "may". The fact check can't see a lost "not".
- Don't invent an example, a number or an opinion to make a sentence concrete. If the text has no fact to offer, cut the sentence, or ask the user for the fact.
- Prefer deleting to rephrasing. Many flagged phrases can go without a replacement.
- Keep the headings and the order unless the user asks for more.
- Don't add mistakes, slang or jokes to make it look human.
- Weak signs are normal in human writing. Fix the strong sign in the paragraph first, then look again.

## Match a voice

If the user gives a sample of their own writing, note four things before you rewrite: the usual sentence length, contractions or not, how the writer addresses the reader, and which technical words stay unexplained. Follow the sample where it differs from your habit. Don't copy its sentences or facts.

## Text without a file

```bash
python3 TOOL lint - < notes.txt
```
