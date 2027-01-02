// The page: the title, the counts, the two tabs. Start reading here.
// How it works: board.js asks the server for news each second and puts them in `board`;
// each component below draws a part of it, and Vue redraws what changed.
import { createApp, nextTick } from "./vue.js";
import { board, refresh, unfold } from "./board.js";
import BudgetLine from "./budget.js";
import ChatCard from "./chat.js";
import PunPopup from "./pun.js";
import { shoutNews } from "./shout.js";
import Workshop from "./workshop.js";
import { count, dollars, length } from "./words.js";

const COURT = { title: "⚖️ The court is in session", floor: "Who has the floor", docket: "Court record" };
const PLAIN = { title: "Claude Code, live", floor: "Sessions", docket: "Open decision logs" };

const App = {
  name: "App",
  components: { BudgetLine, ChatCard, PunPopup, Workshop },

  template: `
    <header>
      <h1 id="title">{{ words.title }}</h1>
      <span id="link" role="status" :class="{ lost: board.lost }">{{ board.link }}</span>
    </header>

    <template v-if="state">
      <budget-line v-if="state.budget" :budget="state.budget"></budget-line>
      <p v-if="total" id="total" class="soft">{{ total }}</p>

      <div id="counts" role="status">
        <button v-if="waiting.length" type="button" @click="showWaiting"><span class="tag waiting"><b>{{ waiting.length }}</b>❗ waiting for your answer</span></button>
        <span v-else class="tag soft"><b>0</b>❗ waiting for your answer</span>
        <span class="tag" :class="working ? 'working' : 'soft'"><b>{{ working }}</b>▶ working</span>
        <span class="tag" :class="yourTurn ? 'your_turn' : 'soft'"><b>{{ yourTurn }}</b>✋ your turn</span>
      </div>

      <nav v-if="wishes !== null" id="tabs" aria-label="Pages">
        <button type="button" :aria-pressed="board.tab === 'chats'" @click="board.tab = 'chats'">Chats</button>
        <button type="button" :aria-pressed="board.tab === 'workshop'" @click="board.tab = 'workshop'">🔧 Workshop{{ wishes ? " (" + wishes + ")" : "" }}</button>
      </nav>

      <div v-show="board.tab === 'chats'" id="chats">
        <section>
          <div class="head">
            <h2>{{ words.floor }}</h2>
            <button v-if="chats.length > 1" type="button" id="all" @click="unfold(ids, !allOpen)">{{ allOpen ? "Fold all" : "Unfold all" }}</button>
          </div>
          <div id="floor" class="grid">
            <p v-if="!chats.length" class="empty">No recent session. Start one with the court-live plugin enabled.</p>
            <div v-for="team in teams" :key="team.key" :class="team.chats.length > 1 ? 'team' : 'alone'">
              <div v-if="team.chats.length > 1" class="name">📁 {{ team.name }} · {{ team.chats.length }} chats in the same project</div>
              <div class="grid">
                <chat-card v-for="chat in team.chats" :key="chat.id" :chat="chat" :from="barsFrom"></chat-card>
              </div>
            </div>
          </div>
          <div v-if="chats.length" id="legend" class="legend soft">
            <span>The bars cover the last {{ length(state.now - barsFrom) }}:</span>
            <span><i style="background: var(--work)"></i>working</span>
            <span><i style="background: var(--wait)"></i>held for your answer</span>
            <span><i style="background: var(--turn)"></i>your turn</span>
            <span><i style="background: var(--line)"></i>no activity yet</span>
          </div>
        </section>

        <section>
          <h2>{{ words.docket }}</h2>
          <div id="docket" class="grid">
            <p v-if="!state.cases.length" class="empty">No open decision log in these sessions' projects (docs/decisions/).</p>
            <article v-for="log in state.cases" :key="log.project + '/' + log.topic" class="card">
              <div class="name plate">{{ log.topic }}</div>
              <div class="soft">{{ log.project }} · mode: {{ log.mode }}</div>
              <p v-if="log.waiting" class="your_turn">✋ Waiting on: {{ log.waiting }}</p>
              <p v-if="log.next">Next: {{ log.next }}</p>
              <p v-if="log.done" class="soft">Done: {{ log.done }}</p>
              <p v-if="log.unproven" class="soft">Not on server: {{ log.unproven }}</p>
            </article>
          </div>
        </section>
      </div>

      <workshop v-if="state.answers" :shown="board.tab === 'workshop'" @found="found"></workshop>
      <div id="pun" aria-live="polite">
        <pun-popup v-if="pun" :key="pun.id" :pun="pun" v-model:votes="votes"></pun-popup>
      </div>
    </template>`,

  data: () => ({
    board,
    wishes: null,  // how many suggestions, null without a Workshop
    votes: null,   // how many votes on puns the skill has not learned from yet, null without a Workshop
  }),

  computed: {
    state() { return board.state; },
    chats() { return board.state.sessions; },
    ids() { return this.chats.map(chat => chat.id); },
    allOpen() { return this.ids.every(id => board.open.includes(id)); },
    words() { return this.state && this.state.plain ? PLAIN : COURT; },

    waiting() { return this.chats.filter(chat => chat.waits.length); },
    working() { return this.chats.filter(chat => !chat.waits.length && chat.shown === "working").length; },
    yourTurn() { return this.chats.filter(chat => !chat.waits.length && ["your_turn", "error"].includes(chat.shown)).length; },

    // The newest pun not seen yet, but never over a chat that waits for you.
    pun() {
      if (this.waiting.length) return null;
      return this.chats.filter(chat => chat.pun)
        .map(chat => ({ ...chat.pun, id: chat.id + chat.pun.since, project: chat.project }))
        .filter(pun => !board.seenPuns.includes(pun.id))
        .sort((a, b) => b.since - a.since)[0] || null;
    },

    total() {
      const today = this.state.costs && this.state.costs.today;
      if (!today || !today.chats || !(today.usd || today.unknown)) return "";
      return "All chats today: " + dollars(today) + " in " + count(today.chats, "chat") + ", at Anthropic list prices";
    },

    // Chats of one repository share a frame.
    teams() {
      const teams = new Map();
      for (const chat of this.chats) {
        const key = chat.repository || chat.id;
        if (!teams.has(key)) teams.set(key, { key, name: key.split(/[\\/]/).pop(), chats: [] });
        teams.get(key).chats.push(chat);
      }
      return [...teams.values()];
    },

    // All the bars share one time axis: from the first chat, between 5 minutes and an hour ago.
    barsFrom() {
      const now = this.state.now, first = Math.min(now, ...this.chats.map(chat => chat.start));
      return now - Math.min(3600, Math.max(300, now - first));
    },
  },

  watch: {
    // What is outside <main>: the animals, and the name of the browser's tab.
    state(state) {
      const asks = this.waiting.flatMap(chat => chat.waits.map(ask => chat.id + ask.since));
      const reviews = this.chats.filter(chat => chat.floor.some(agent => agent.name === "kenji-reviewer")).map(chat => "review " + chat.id);
      document.body.classList.toggle("court", !state.plain);
      document.body.classList.toggle("holding", asks.length > 0);
      document.body.classList.toggle("reviewing", reviews.length > 0);
      document.title = (asks.length ? "(" + asks.length + ") " : "") + (state.plain ? "Claude live" : "Court live");
      if (!state.plain) shoutNews(asks, reviews);
    },
  },

  methods: {
    length, unfold,
    found(wishes, votes) {
      this.wishes = wishes;
      this.votes = wishes === null ? null : votes;
      if (wishes === null) board.tab = "chats";
    },
    async showWaiting() {
      board.tab = "chats";
      await nextTick();
      document.querySelector("#floor .card.wait").scrollIntoView({ block: "start" });
    },
  },
};

// A mistake in a component is written at the top of the page, in Vue's own words.
// problem() is in index.html.
const app = createApp(App);
app.config.errorHandler = (error, component, info) => { console.error(error); problem(String(error), "in: " + info); };
app.config.warnHandler = (message, component, trace) => { console.warn(message, trace); problem(message, trace); };
app.mount("#app");
refresh();
