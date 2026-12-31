# The court-live page, explained with drawings

Read this before you change the page. It shows what is on the screen, how the data
moves, and which file does what. How to start the page from your clone and how to
install a change is in [court-live.md](court-live.md#change-the-page-yourself).

All the files are in `plugins/court-live/page/`.

## 1. What you see, and its file

![The page, with the name of the component and of its file on each part](assets/court-live-map.webp)

The animals are not in this picture: they are drawn in `index.html`, outside Vue. Nor is
the pop-up of a pun (`pun.js`), which shows only now and then. The
chats are made up.

## 2. The components

A **component** is one piece of the page, with its HTML and its code together. Each
one can contain others.

```mermaid
flowchart TD
    App["<b>App</b><br/>title, counts, tabs, court record<br/><i>app.js</i>"]
    Budget["<b>BudgetLine</b><br/>the budget bar<br/><i>budget.js</i>"]
    Card["<b>ChatCard</b><br/>the card of one chat<br/><i>chat.js</i>"]
    Workshop["<b>Workshop</b><br/>the Workshop tab<br/><i>workshop.js</i>"]
    Pun["<b>PunPopup</b><br/>a pun, in the corner<br/><i>pun.js</i>"]
    Ask["<b>Ask</b><br/>one request of Claude<br/><i>answers.js</i>"]
    Reply["<b>ReplyForm</b><br/>your next message<br/><i>answers.js</i>"]
    Permission["<b>PermissionForm</b><br/>Allow once / Refuse<br/><i>answers.js</i>"]
    Question["<b>QuestionForm</b><br/>the choices<br/><i>answers.js</i>"]

    App --> Budget
    App -->|one per chat| Card
    App --> Workshop
    App -->|a new pun| Pun
    Card -->|one per request| Ask
    Card -->|when it is your turn| Reply
    Ask -->|a permission| Permission
    Ask -->|a question| Question
```

There is also `Clock` (in `answers.js`), the small "2m 10s" on the cards.

## 3. How the page stays up to date

Everything on the page comes from one object, `board`, in `board.js`. You never
change the screen yourself: you change the data, and Vue redraws what uses it.

```mermaid
flowchart TD
    Claude["Claude Code"]
    Files[("one file<br/>per session")]
    Server["Python server<br/><i>court_live.py</i>"]
    Refresh["refresh()<br/><i>board.js</i>"]
    Board[("<b>board</b><br/>all the data<br/><i>board.js</i>")]
    Screen["the components,<br/>on your screen"]

    Claude -->|hooks add a line| Files
    Files -->|reads| Server
    Server -->|"news, each second<br/>GET /state"| Refresh
    Refresh -->|writes| Board
    Board -->|Vue redraws| Screen
```

## 4. What happens when you click "Allow once"

```mermaid
sequenceDiagram
    actor You
    participant Form as PermissionForm<br/>answers.js
    participant Board as board.js
    participant Server as court_live.py
    participant Claude as Claude Code

    Claude->>Server: may I run this command?
    Note over Claude: a hook waits for the answer
    Server->>Board: the request, in the next news
    Board->>Form: Vue draws the form
    You->>Form: click "Allow once"
    Form->>Board: send(), then post()
    Board->>Server: POST /answer
    Server->>Claude: allowed
    Note over Claude: goes on
    Server->>Board: next news, without the request
    Board->>Form: Vue removes the form
```

If you answer in the terminal instead, the request also leaves the news, and the
form goes away.

## 5. The other files

| File | Role |
|---|---|
| `index.html` | the empty page and the animals; it loads `app.js`, which draws the rest |
| `style.css` | colours, sizes, spacing |
| `words.js` | emojis, durations, prices, names of the states |
| `shout.js` | "NOT SO FAST!", "OBJECTION!", "TAKE THAT!" |
| `vue.js` | Vue itself: never edit it |

## 6. Reading a component

A small made-up one, with the parts you find in the real ones:

```js
export default {
  props: ["chat"],              // what the parent gives

  template: `
    <p v-if="cost">{{ cost }}</p>
    <button @click="hello">Hello</button>`,

  computed: {                   // values worked out from the data
    cost() { return this.chat.usd ? "$" + this.chat.usd : ""; },
  },

  methods: {                    // what the buttons do
    hello() { alert(this.chat.project); },
  },
};
```

| In a template | Meaning |
|---|---|
| `{{ cost }}` | write this value here |
| `v-if="cost"` | only when there is one |
| `v-for="ask in chat.waits"` | once for each |
| `:class="state"` | a `:` means: the value is code, not text |
| `@click="hello"` | when you click, run this method |
| `v-model="form.why"` | a text field and a value that follow each other |
| `<chat-card>` | the component `ChatCard`, put here |

When you add, rename or remove a component, update the drawing in part 2. It is text:
GitHub turns it into a picture.
