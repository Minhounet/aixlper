## `dajare-humour`: the author's humour, a skill that learns

**Asked by the author:** add their style of humour (Raymond Devos, French
puns), able to learn. Skill or agent?

**Decided:** a skill. A pun needs the context of the session, and none of the
agent criteria applies. *Dajare* is Japanese for a pun.

**Where the learning goes.** First idea: a private file outside the repo.
Rejected by the author: the examples improve the skill, so they belong in its
folder, in Git, and on their machine the installed skill is a link to the
clone. Two consequences kept as rules: on a plain copy, show the line instead
of writing it (an update would erase it), and nothing private in an example,
since the repo is public.

**First lesson.** Of the first four attempts, the author said "not really
pun": most were absurd remarks without a real double meaning. Hence the test
at the top of the skill: name the pivot and its two meanings, or drop it. The
fourth, *commit d'office*, has a true pivot, so it stays, waiting for an opinion.

**Examples in a reference:** a single pun needs only the rules; the collection
is read to learn or to write several, so it can grow without a cost each time.

**Not done:** the author hasn't rated the new examples, and the line in
`global/CLAUDE.md` that would ask for a pun at the end of a task isn't added.

## `dajare-humour`: sarcastic, from time to time, accepted by the author

**Asked by the author:** more sarcastic; a pun from time to time is fine; with
the link, they can accept a change or not.

- **Tone:** false praise turned around by the pivot. Aimed at the code, the tool
  or the AI, never at a person. The pivot test stays first.
- **Frequency:** "at the end of every task" became "about once in five, when a
  good pivot is there". The number is a first guess, to adjust in use. The line
  is now in `global/CLAUDE.md` ("Humour"), so the skill loads only when a pun is coming.
- **Learning:** a new example is written in the clone but not committed until
  the author accepts it, an exception to this repo's auto-commit policy.

Five sarcastic examples added, waiting for an opinion.

## `dajare-humour`: the pun first, not too cynical

**The author, on the five sarcastic examples:** it must have puns, and not be
too cynical. "Sarcastic" had been taken too far: contempt, doom, no tests. The
tone is now a light, friendly teasing, and comes after the pun. The example in
the `SKILL.md` was replaced, since it sets the tone more than the rule does.
Five new examples lean on sound (*pull/poule*, *verts/vers*, *Java/ça va*) and
on words with two plain meanings. They wait for an opinion.

## `dajare-humour`: the first two liked puns

**The author picked two of five:** *pull/poule* and *Java/ça va*. Both make a
technical word sound like an everyday French one, so the skill now tries that
kind first (a lead from two examples, not a proof). The tone example in the
`SKILL.md`, *verts/vers*, wasn't picked: replaced by *pull/poule*. The other
three stay in the collection as not picked, without a reason.

## `dajare-humour`: a pop-up on the court-live page

**Asked by the author:** can the dashboard handle the puns, like a pop-up?

- **How it travels:** the pun is on a line that starts with 🥁. The hook that
  already runs at the end of a turn records it, so Claude spends nothing more.
  The line is left out of "how the turn ended" on the card.
- **When:** the newest pun not seen, hidden while any chat waits for an answer,
  and without taking the focus. What was seen is kept by the browser.
- **The vote is a Workshop note** (`liked:` / `fell flat:`), not a change to the
  skill: the Workshop's rule, "no skill is ever changed from here", stands, and
  no new way into the server was needed. The skill takes the votes the next time
  it adds to its collection, and improve mode sees them too. Without a clone
  there is nowhere to learn, so only "Close" is shown.

**Not tried:** a real session where Claude writes the pun and learns from the vote.

## `dajare-humour`: the skill improves itself

**The author:** "a great candidate for self improvement". It is: the feedback is
one click, honest, frequent, and a mistake costs nothing.

**The gap:** votes were kept, but read only when a pun happened to be added.
Now the skill counts them when it loads and, from five, offers a pass
(`references/improve.md`). Not improve mode: no transcript to read and no
inspector needed, only a short list of votes. Improve mode still sees them.

**Guards, since the skill edits its own rules:**
- three votes that agree for a lesson, and the contrary ones are counted;
- at most two changes a pass, accepted one by one; a rule can also be removed,
  so the file doesn't only grow;
- one pun in four of another kind, or the favourite kind would be the only one
  ever voted on;
- the pivot test, the limits and the privacy rule are out of reach.

**Not tried** with real votes. Five and three are first guesses.

## `dajare-humour`: the first real runs, and no more counting

Four headless runs on Sonnet (`claude -p`, asked for a pun). The skill loaded,
wrote a true pun each time but one a bit forced (*plan/plant d'exécution*), and
the hook recorded the line: *image Docker, couches, propre*; *JOIN, mal aux
jointures*.

**Problem found:** counting the votes before a pun asked for a permission, since
the notes file is outside the project. An allow rule for `grep` plus
`Read(~/.claude/aixlper-notes.md)` didn't change it. The page knows the votes
already, so it does the counting: from five, the pop-up gives the words to say
("apprends de mes votes"). A pun now costs no command. Run again: no permission.

Also: French spaces before `: ; ? !` no longer let the sign start a line.

## `dajare-humour`: short and direct

**The author, on the Docker pun:** a little long, "my way of talking is more
direct and less verbose". "Two sentences at most" became ten words at most, with
a before/after example, and the tone example is now the shortest liked pun.
