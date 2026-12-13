# Patterns

Generated from `scripts/ai_text_humanizer/patterns/en.toml`. Don't edit this file by hand.

A pattern marked *weak alone* is normal in human writing. It is reported only when the same paragraph also has a strong sign, or at least three different weak ones.

<!-- humanizer-lint: off -->

## chatbot-opener

The first words of a chat reply were pasted along with the text.

- Fix: Delete it and start with the content.
- Before: Certainly! The config file has three sections.
- After: The config file has three sections.

## chatbot-closer

The closing offer of a chat reply means nothing to a reader of a document.

- Fix: Delete the offer.
- Before: Restart the server. I hope this helps!
- After: Restart the server.

## model-self-reference

The model talks about itself.

- Fix: Delete the sentence, and check the claim it was hedging.
- Before: As an AI language model, I can't test this command.
- After: We have not tested this command.

## knowledge-hedge

The text excuses a gap in the model's knowledge instead of giving a source.

- Fix: Look the fact up and state it, or leave it out.
- Before: While specific details are limited, the tool was released in 2021.
- After: The tool was released in 2021.

## citation-leftover

Internal citation marks of a chat tool were copied into the text.

- Fix: Replace it with a link to the real source, or delete it.
- Before: The limit is 100 requests. turn0search3
- After: The limit is 100 requests.

## unfilled-placeholder

A blank of a template was never filled in.

- Fix: Fill it in, or remove the sentence.
- Before: Contact [Your Name] for access.
- After: Contact the platform team for access.

## not-x-but-y

It denies something nobody said, only to make the next claim sound bigger.

- Fix: State the second half directly and drop the contrast.
- Before: It's not just a feature, it's a shift in how teams work.
- After: Teams can now edit the same file at once.

## more-than-just (weak alone)

The same contrast in a shorter form.

- Fix: Say what it is.
- Before: It is more than just a cache.
- After: It is a cache with a query API.

## no-x-no-y-just-z

A slogan rhythm that takes the place of a description.

- Fix: Name what is needed and what is not, in one plain sentence.
- Before: No setup. No hassle. Just results.
- After: It runs without a config file.

## staged-question

A question the writer answers at once. It delays the point.

- Fix: Turn the question and its answer into one statement.
- Before: We cached the query. The result? Pages load faster.
- After: We cached the query, and pages load faster.

## staged-reveal

The sentence announces a point instead of making it.

- Fix: Delete the announcement and keep the point.
- Before: Here's the thing: retries hide real errors.
- After: Retries hide real errors.

## empty-closer

A closing line that repeats the mood and adds no information.

- Fix: End on the last fact.
- Before: The cache is shared, and that makes all the difference.
- After: The cache is shared between workers.

## signposting

The text talks about itself instead of starting.

- Fix: Delete it and start with the first real sentence.
- Before: Let's dive into the settings. Each one has a default.
- After: Each setting has a default.

## participle-tail

An -ing phrase at the end claims importance without evidence.

- Fix: Cut the phrase, or give the evidence in its own sentence.
- Before: The release added 12 checks, underscoring its commitment to quality.
- After: The release added 12 checks.

## adjective-triple (weak alone)

Three adjectives in a row often stand in for one exact word.

- Fix: Keep the one you can prove.
- Before: It is a powerful, reliable, and intuitive tool.
- After: It is a reliable tool.

## ai-vocabulary

These words became much more common in text written with chat assistants.

- Fix: Use the plain word you would say aloud.
- Before: This guide delves into caching.
- After: This guide explains caching.

## soft-vocabulary (weak alone)

Useful words that lose their meaning when they pile up.

- Fix: Say what it does, or cut the word.
- Before: A robust way to leverage logs.
- After: A way to search logs.

## inflated-importance

It tells the reader that something matters instead of showing it.

- Fix: Give the effect or the number. If there is none, cut the sentence.
- Before: Caching plays a crucial role in performance.
- After: Caching cut the load time from 900 ms to 200 ms.

## copula-dodge (weak alone)

"Serves as" where "is" would do.

- Fix: Write "is" or "has".
- Before: The README serves as the manual.
- After: The README is the manual.

## todays-world-opener

An opening that would fit any text.

- Fix: Delete it. The next sentence is usually the real opening.
- Before: In today's fast-paced digital world, backups fail.
- After: Backups fail.

## sales-talk

Advertising phrases that promise and don't describe.

- Fix: Describe what the reader can do now that they couldn't before.
- Before: Take your workflow to the next level.
- After: Run the checks on every commit.

## travel-brochure

Stock scenery from travel and company pages.

- Fix: Give the place, the date or the size.
- Before: The office is nestled in the old harbour.
- After: The office is in the old harbour.

## challenges-and-future

A stock ending about unnamed challenges and a bright future.

- Fix: Name the problem and the next step, or stop earlier.
- Before: Despite these challenges, the project keeps growing.
- After: The project still lacks Windows support.

## vague-source (weak alone)

It borrows authority from people it doesn't name.

- Fix: Name the source and link it, or remove the claim.
- Before: Experts agree that tests help.
- After: Tests caught 9 of the 11 bugs we shipped last year.

## filler-note (weak alone)

The words before "that" can always go.

- Fix: Start with what comes after "that".
- Before: It is important to note that keys expire.
- After: Keys expire.

## stacked-hedge (weak alone)

Two hedges say no more than one.

- Fix: Keep one hedge, or none if you know.
- Before: This could potentially break the build.
- After: This can break the build.

## stiff-transition (weak alone)

A connecting word at the start of a sentence that connects nothing.

- Fix: Remove it. If the sentences no longer fit together, fix their order.
- Before: Moreover, the parser is faster.
- After: The parser is faster.

## stock-phrase (weak alone)

Set phrases that take space and carry no content.

- Fix: Cut it, or name the things.
- Before: When it comes to speed, it wins.
- After: It is faster.

## whether-you-are (weak alone)

It tries to address everybody and so speaks to nobody.

- Fix: Say who it is for.
- Before: Whether you're a beginner or a pro, it helps.
- After: It is for people who know Git.

## decorative-emoji

Emoji as decoration before a heading or list item. Screen readers read each one aloud.

- Fix: Remove the emoji.
- Before: - 🚀 Fast builds
- After: - Builds finish in 4 seconds

## bold-lead-in (weak alone)

A list where each item starts with a bold label and a colon is a common chat layout.

- Fix: If the labels only repeat the text, write plain items or a paragraph.
- Before: - **Speed:** The build is fast.
- After: - The build takes 4 seconds.

## bold-everywhere (weak alone)

When much is bold, nothing stands out.

- Fix: Keep one bold phrase per section at most.
- Before: Use **tabs**, not **spaces**, in **every** file.
- After: Use tabs in every file.

## em-dash (weak alone)

Fine on its own. Together with other signs, it often marks a tacked-on remark.

- Fix: Use a comma, a colon or a new sentence.
- Before: The cache is small — and fast.
- After: The cache is small and fast.

## curly-quotes (weak alone)

Normal in typeset text. In a plain Markdown file they can show that text was pasted.

- Fix: Use straight quotes if the rest of the file does.
- Before: Set the mode to “strict”.
- After: Set the mode to "strict".
