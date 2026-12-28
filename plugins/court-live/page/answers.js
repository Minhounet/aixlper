// What a chat asks you, and the forms to answer: a permission, a question, your next message.
import { reactive } from "./vue.js";
import { board, post } from "./board.js";
import { justAnswered, shout } from "./shout.js";
import { age, asText } from "./words.js";

// What you type is kept here, by request, so nothing that redraws a card can lose it.
const drafts = new Map();

function draft(id, empty) {
  if (!drafts.has(id)) drafts.set(id, reactive({ ...empty, note: "", busy: false }));
  return drafts.get(id);
}

// Your next message to each chat. Kept by chat: when Claude goes on by itself while
// you write, the form goes away, and your text is there again at its next pause.
export const messages = reactive({});

async function send(id, answer) {
  const form = drafts.get(id);
  form.busy = true;
  form.note = "Sending…";
  const code = await post("/answer", { id, answer });
  if (code === 200) {
    form.note = "Sent.";
    justAnswered();
    shout(answer.allow === false ? "OBJECTION!" : "TAKE THAT!");
  } else if (code === 409) {
    form.note = "Already answered elsewhere, or no longer waiting.";
  } else {
    form.note = "Not sent. Answer in the terminal, or try again.";
    form.busy = false;
  }
  return code === 200;
}

export const Clock = {
  props: ["since"],
  template: `<span class="soft">{{ age(board.now - since) }}</span>`,
  data: () => ({ board }),
  methods: { age },
};

const PermissionForm = {
  props: ["ask"],

  template: `
    <p v-if="ask.risks.length" class="risk">⚠ Look closely, it contains: {{ ask.risks.join(", ") }}</p>
    <details :open="short">
      <summary>Everything it will do{{ lines > 1 ? " (" + lines + " lines)" : "" }}</summary>
      <template v-for="[name, value] in inputs" :key="name">
        <div class="soft key">{{ name }}</div>
        <pre>{{ value }}</pre>
      </template>
    </details>
    <textarea v-model="form.why" rows="1" :placeholder="hint" :aria-label="hint"></textarea>
    <div class="acts">
      <button type="button" class="main" :disabled="form.busy" @click="send(ask.id, { allow: true })">Allow once</button>
      <button type="button" :disabled="form.busy" @click="send(ask.id, { allow: false, text: form.why })">Refuse</button>
      <span class="soft">{{ form.note }}</span>
    </div>`,

  data() {
    return { form: draft(this.ask.id, { why: "" }), hint: "If you refuse: why, or what to do instead (optional)" };
  },

  computed: {
    // Everything Claude sends to the tool, minus a description already written above.
    inputs() {
      return Object.entries(this.ask.input)
        .filter(([name, value]) => name !== "description" || !this.alreadyShown(value))
        .map(([name, value]) => [name, asText(value)]);
    },
    text() {
      return Object.values(this.ask.input).filter(value => !this.alreadyShown(value)).map(asText).join("\n");
    },
    lines() {
      return this.text.split("\n").length;
    },
    // Open at once when it is short, or holds a word worth a look.
    short() {
      return this.ask.risks.length > 0 || !this.ask.about || (this.lines <= 3 && this.text.length <= 200);
    },
  },

  methods: {
    send,
    alreadyShown(value) {
      return typeof value === "string" && value.replace(/\s+/g, " ").trim() === this.ask.about;
    },
  },
};

const QuestionForm = {
  props: ["ask"],

  template: `
    <fieldset v-for="(q, i) in questions" :key="i">
      <legend>{{ q.question }}</legend>
      <label v-for="option in q.options" class="opt">
        <input :type="q.multiSelect ? 'checkbox' : 'radio'" :name="ask.id + i" :value="option.label"
               v-model="form.chosen[i]" @change="choose(i)">
        <span>{{ option.label }}<span class="soft">{{ option.description }}</span></span>
      </label>
      <textarea v-model="form.typed[i]" rows="1" placeholder="Or type your own answer"
                aria-label="Or type your own answer" @input="type(i)"></textarea>
    </fieldset>
    <div class="acts">
      <button type="button" class="main" :disabled="form.busy" @click="answer">Answer</button>
      <span class="soft">{{ form.note }}</span>
    </div>`,

  data() {
    const questions = this.ask.input.questions;
    return {
      questions,
      form: draft(this.ask.id, {
        chosen: questions.map(q => (q.multiSelect ? [] : "")),  // several answers, or only one
        typed: questions.map(() => ""),
      }),
    };
  },

  methods: {
    // With only one answer allowed, choosing empties the text, and typing empties the choice.
    choose(i) {
      if (!this.questions[i].multiSelect) this.form.typed[i] = "";
    },
    type(i) {
      if (!this.questions[i].multiSelect && this.form.typed[i].trim()) this.form.chosen[i] = "";
    },
    answer() {
      const answers = {};
      this.questions.forEach((q, i) => {
        const chosen = [].concat(this.form.chosen[i]);
        const labels = q.options.map(option => option.label).filter(label => chosen.includes(label));
        answers[q.question] = [...labels, this.form.typed[i].trim()].filter(Boolean).join(", ");
      });
      if (Object.values(answers).includes("")) this.form.note = "Answer every question first.";
      else send(this.ask.id, { answers });
    },
  },
};

export const ReplyForm = {
  props: ["reply", "chat"],  // chat: its id

  template: `
    <textarea v-model="messages[chat]" :disabled="form.busy" rows="3" :placeholder="hint" :aria-label="hint"></textarea>
    <div class="acts">
      <button type="button" class="main" :disabled="form.busy" @click="answer">Send</button>
      <span class="soft">{{ form.note }}</span>
    </div>`,

  data() {
    return {
      messages,
      form: draft(this.reply.id, {}),
      hint: this.reply.typed ? "Write to Claude: it is typed in the terminal for you"
        : "Your next message. Claude may ask you to confirm it in the terminal",
    };
  },

  methods: {
    async answer() {
      const text = messages[this.chat] || "";
      if (!text.trim()) this.form.note = "Write a message first.";
      else if (await send(this.reply.id, { text })) messages[this.chat] = "";
    },
  },
};

// One request of a chat. Without an id, only the terminal can answer it.
export const Ask = {
  components: { Clock, PermissionForm, QuestionForm },
  props: ["ask"],

  template: `
    <div class="ask">
      <div class="row">
        <span class="tag">{{ ask.kind === "permission" ? "🔒 Permission to give" : "❓ Question to answer" }}</span>
        <clock :since="ask.since"></clock>
      </div>
      <p v-if="!ask.id || ask.kind !== 'question'" class="big">{{ ask.about || ask.text || "See the terminal" }}</p>
      <p class="soft">Asked by {{ ask.who }}{{ ask.about ? " · " + ask.text.split(" · ")[0] : "" }}{{ ask.id ? "" : " · answer in the terminal" }}</p>
      <template v-if="ask.id">
        <question-form v-if="ask.kind === 'question'" :ask="ask"></question-form>
        <permission-form v-else :ask="ask"></permission-form>
      </template>
    </div>`,
};
