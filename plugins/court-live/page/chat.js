// The card of one chat: its title, what it asks, what it does, and once unfolded its conversation.
import { Ask, Clock, messages, ReplyForm } from "./answers.js";
import { board, COLOURS, unfold } from "./board.js";
import { count, dollars, emoji, length, STATES, withVersion } from "./words.js";

export default {
  name: "ChatCard",
  components: { Ask, Clock, ReplyForm },
  props: ["chat", "from"],  // from: the time where the bars of all the chats start

  template: `
    <article class="card" :class="{ wait: chat.waits.length }" :data-chat="chat.id" :style="{ '--chat': colour }">
      <span class="burst" aria-hidden="true">NOT SO FAST!</span>
      <div class="name plate" :data-emoji="sign">{{ chat.project }}</div>

      <p class="task">{{ title }}</p>
      <div v-if="!chat.waits.length" class="row">
        <span class="tag" :class="state">{{ STATES[state] }}<i v-if="state === 'working'" class="dot"></i></span>
        <clock :since="chat.since"></clock>
      </div>

      <div class="asks" aria-live="polite">
        <ask v-for="ask in chat.waits" :key="ask.id || ask.since" :ask="ask"></ask>
      </div>

      <p v-if="step" class="step">{{ state === "working" ? "Now: " : "Last: " }}{{ step }}</p>
      <div class="bar" role="img" :aria-label="worked">
        <i v-for="part in bar" :class="'b-' + part.state" :style="{ left: part.left + '%', width: part.width + '%' }"></i>
      </div>
      <div class="facts">
        <span class="soft">{{ worked }}</span>
        <span v-if="cost" class="soft">Cost: {{ cost }}</span>
        <span class="soft">{{ count(chat.calls, "action") }}</span>
        <span v-if="chat.helpers" class="soft">{{ count(chat.helpers, "helper agent") }}{{ helpersNow }}</span>
        <span v-if="chat.skills.length" class="soft">Skills: {{ skills }}</span>
      </div>

      <div class="acts">
        <button type="button" class="fold" :aria-expanded="open" :aria-label="'Conversation of ' + chat.project"
                @click="unfold([chat.id], !open)">{{ open ? "▾ Fold" : "▸ Unfold" }}</button>
      </div>
      <div v-if="open" class="more">
        <div class="soft">Session {{ chat.id.slice(0, 8) }}</div>
        <p v-if="chat.task" class="soft">Your first message: {{ chat.task }}</p>
        <p v-if="chat.prompt !== chat.task" class="soft">You, last: {{ chat.prompt }}</p>
        <template v-if="chat.reply">
          <pre class="said">{{ chat.reply.message }}</pre>
          <reply-form :key="chat.reply.id" :reply="chat.reply" :chat="chat.id"></reply-form>
        </template>
        <p v-else-if="chat.text">{{ chat.text }}</p>
        <p v-if="!chat.reply && messages[chat.id]" class="soft">Your message is not sent, it is kept for the next pause: {{ messages[chat.id] }}</p>
        <ul v-if="chat.floor.length">
          <li v-for="agent in chat.floor" :class="{ sub: !agent.main }">
            <div class="row"><span class="name">{{ withVersion(agent.name, agent.version) }}</span><clock :since="agent.since"></clock></div>
            <div class="soft">{{ doing(agent) }}</div>
          </li>
        </ul>
      </div>
    </article>`,

  data: () => ({ STATES, messages }),

  computed: {
    // The title comes with the costs, later than the rest.
    spent() {
      const costs = board.state.costs;
      return (costs && costs.sessions[this.chat.id]) || {};
    },
    title() {
      return this.spent.title || this.chat.title || "No message yet";
    },
    cost() {
      return this.spent.usd || this.spent.unknown ? dollars(this.spent) : "";
    },
    sign() {
      return emoji(this.spent.title || this.chat.title, this.chat.task);
    },
    colour() {
      return COLOURS[board.colours[this.chat.id]];
    },
    open() {
      return board.open.includes(this.chat.id);
    },
    state() {
      if (this.chat.waits.length) return "waiting";
      return this.chat.shown === "waiting" ? this.chat.state : this.chat.shown;
    },
    // One line: what it does now, or how it ended.
    step() {
      if (this.chat.waits.length) return "";
      const call = this.chat.floor.map(agent => agent.call).find(Boolean);
      if (call) return call.detail || call.tool;
      if (this.state === "working") return "Thinking";
      return (this.chat.text || "").replace(/^\s*(?:[-*#>]+|\d+\.)\s+|\*\*|`/g, "");
    },
    helpersNow() {
      const helpers = this.chat.floor.filter(agent => !agent.main);
      return helpers.length ? ", now: " + helpers.map(a => withVersion(a.name, a.version)).join(", ") : "";
    },
    skills() {
      return this.chat.skills.map(name => withVersion(name, this.chat.versions[name])).join(" → ");
    },
    // The states of the chat, one after the other, each with its start and its end.
    parts() {
      const line = this.chat.timeline;
      return line.map(([start, state], i) => ({ state, start, end: i + 1 < line.length ? line[i + 1][0] : board.state.now }));
    },
    worked() {
      const total = state => this.parts.filter(p => p.state === state).reduce((sum, p) => sum + p.end - p.start, 0);
      const held = total("waiting");
      return "Worked " + length(total("working")) + (held >= 1 ? ", held " + length(held) + " for your answers" : "");
    },
    bar() {
      const percent = 100 / (board.state.now - this.from);
      return this.parts.filter(p => p.end > this.from && p.state !== "idle" && STATES[p.state]).map(p => {
        const start = Math.max(p.start, this.from);
        return { state: p.state, left: (start - this.from) * percent, width: (p.end - start) * percent };
      });
    },
  },

  methods: {
    count, unfold, withVersion,
    doing(agent) {
      return agent.call ? [agent.call.tool, agent.call.detail].filter(Boolean).join(" · ") : "Thinking";
    },
  },
};
