# Improving the skill from the votes

> Read this when the user agrees to let the skill learn from the votes that
> wait, or asks to improve it. One pass, then back to work.

The votes are the lines `- [ ] <date> dajare-humour: liked: …` and
`… fell flat: …` of `~/.claude/aixlper-notes.md`. A vote is the user's answer
on that pun: never ask for it again.

1. **Sort them in** `puns.md`, under "Liked" or "Fell flat", each with its
   pivot and its kind (the table of `SKILL.md`). The same pun twice: keep one,
   with the latest vote. Leave out a pun that names a client, a colleague, a
   ticket or anything internal.
2. **Count by kind**, over the whole collection: liked and fell flat.
3. **Look for a lesson.** A lesson needs at least three votes that agree, and
   must say what to do differently. Look at the kind, the length, the subject,
   the tone. Check it against the votes that contradict it, and say how many do.
   No lesson is a normal result: don't invent one.
4. **Propose at most two changes to `SKILL.md`**, as exact text, old and new,
   each with its votes: a rule to add, sharpen or remove, or a better tone
   example. Prefer changing a line to adding one. A rule whose votes now say
   the opposite goes away. The tone example is a pun the user liked.
5. **The user accepts or refuses** each change to `SKILL.md`. The sorted votes
   need no second approval.
6. **Write, then settle:** edit the source of the skill, turn the `[ ]` of the
   votes taken into `[x]`, and commit by that repository's rules.

What a pass must never change: a pun needs a pivot with two meanings, the
limits under "When", and the privacy rule. Only the user asks for that.

Report in three lines: votes taken, liked against fell flat, what changed.
