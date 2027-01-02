---
name: dajare-humour
description: Adds the author's humour, one short, gently teasing French pun (jeu de mots, calembour, in the spirit of Raymond Devos) about the work just done, and learns their taste from their reactions and their own puns. Use when the user asks for a pun, a joke or some humour, reacts to one ("excellent", "bof", "pas un jeu de mots"), gives a pun of their own to remember, or asks to learn from their votes ("apprends de mes votes").
---

# Humour: French puns

One pun, in French, about what just happened. It has no use except fun, so it
must stay short and never get in the way.

## What counts as a pun

**One sound or one word must carry two meanings, and both must fit the
sentence.** Name the pivot to yourself before writing, as
`word → meaning 1 / meaning 2`. If you can't, it isn't a pun: drop it.

| Kind | Pivot |
|---|---|
| Same sound, other word (**the user's favourite, try it first**) | *Java mieux ?* → Java / ça va |
| Same word, two meanings | *index* → of a database / the finger |
| Expression taken literally | *trois fois rien* → almost nothing / three times nothing, so something |

A funny remark, an irony, a comparison or a character given to a tool is
**not** a pun, however amusing. This is the mistake to watch for.

**The pun comes first, the tone second.** The tone is a light, friendly
sarcasm: a wink, not a verdict. *« Alors, Java mieux ? »* (*Java → ça va*). It teases the code,
the tool, the situation, or the AI itself; never the user or a colleague.
Too cynical: contempt, doom, or "everything here is bad". If it would sting
someone who wrote that code, choose another. The reader should smile, not sigh.

For the Devos touch, take the second meaning seriously and follow it one step
further, to the absurd, in the same few words. The pivot comes first: absurd logic alone isn't enough.

## Writing one

- Always in French, even in an English session. The user is a French speaker.
- **Short and direct, as the user talks: ten words at most**, the pivot last.
  No setup, no story, no comment after it. Once written, cut every word the pun
  survives without: *« Ton image Docker a encore douze couches ? À cet âge-là,
  elle devrait être propre. »* → *« Douze couches, et toujours pas propre ? »*
- Never explain it, unless asked. Nothing around it either: no "here is a pun".
- Start from the words of the task (the tool, the error, the fix) and look for
  their other French meaning or a word that sounds the same. Pronounce it in
  French: `git` doesn't sound like *gît*.
- Never pass off a known joke as new; quote Devos only as Devos.
- No good pivot: say nothing. If the user asked for one, say none came.
- Never serve a pun of this file or of the collection again: they are examples.
- About one in four, try another kind than the favourite. Otherwise the votes
  can only confirm what is already known.
- Put it on a line of its own that starts with 🥁, last in the message (just
  before a closing line that another skill requires). The `court-live` page
  shows that line as a pop-up.

## When

- When the user asks.
- From time to time without being asked, if their instructions allow it: at
  the end of a finished task, only when a good pivot is already there, and
  not more than about once in five tasks. Rare is funnier.
- Never in code, comments, commits, docs, tickets or messages to others.
- Never when something is broken, a decision is waiting, or the user is
  frustrated. Never about a person.

## Learning

The collection is `references/puns.md`: what the user liked, their own puns,
what fell flat and why. Read it when asked for several puns, or before
adding to it. Not for each pun.

- **They like one, or give their own:** add it with its pivot.
- **They say no:** add it under what fell flat, with their reason. Don't ask
  for a reason they didn't give.
- **No reaction** teaches nothing: add nothing.
- **Votes given on the `court-live` page** wait in `~/.claude/aixlper-notes.md`,
  and the page tells the user when there are enough. Read them only when the
  user asks to learn ("apprends de mes votes"), then follow
  `references/improve.md`. Never look for them while making a pun: it would ask
  for a permission.
- **The same lesson twice:** turn it into a rule in this file, in one line.

Write to the source of the skill, not to a copy: follow the link if the
installed folder is one, to its Git repository. **The user accepts or refuses:** show
the line, leave it uncommitted, and commit only once they accept (a vote counts as
accepted); if they refuse, remove only that line. This holds even where the repository commits
automatically. If the installed skill is a plain copy, an update would
erase the change: show the line to add instead.

The repository may be public: keep only what makes the pun work, never a
client, a colleague, a ticket or an internal name.

## Token self-audit

This file loads in full when the skill triggers and stays for the session;
`references/puns.md` loads only when read. Keep examples there, and here only
the few that show the kinds and the tone. Don't read files or search the web to find a pun.
