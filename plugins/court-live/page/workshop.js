// The Workshop tab: only for who edits the skills (the server says so). It never changes
// a skill: it keeps notes, and gives the command that starts improve mode.
import { get, post } from "./board.js";

export default {
  name: "Workshop",
  props: ["shown"],
  emits: ["found"],  // tells app.js how many suggestions there are, or null without a Workshop, and how many votes on puns

  template: `
    <div v-if="shop" v-show="shown" id="workshop">
      <div class="grid">

        <div class="card">
          <div class="plate">What to improve</div>
          <p class="soft">From the reports of your ci runs, and from your notes.</p>
          <p v-if="!open.length">Nothing for now. A ci run ends with its suggestions, and you can write a note.</p>
          <template v-for="group in groups" :key="group.name">
            <div class="skill">{{ group.name }}</div>
            <label v-for="item in group.items" :key="item.id" class="wish">
              <input type="checkbox" :value="item.id" v-model="ticked">
              <div>
                <div>{{ item.text }}</div>
                <div class="soft"><span v-if="item.state === '>'" class="picked">Picked · </span>{{ origin(item) }}</div>
              </div>
            </label>
          </template>

          <div v-if="listed.length" class="dock">
            <div class="acts">
              <button type="button" class="main" :disabled="!ticked.length || busy" @click="move('pick')">Pick {{ number }} to improve</button>
              <button type="button" :disabled="!ticked.length || busy" @click="move('done')">Hide {{ number }}</button>
              <button v-if="seeHidden" type="button" :disabled="!ticked.length || busy" @click="move('back')">Put {{ number }} back</button>
              <span class="soft">{{ message }}</span>
            </div>
            <template v-if="picked">
              <p>{{ picked }} picked. To start, paste this in a terminal:</p>
              <pre>{{ shop.command }}</pre>
              <div class="acts"><button type="button" @click="copy">{{ copied }}</button></div>
            </template>
          </div>
          <div v-if="hidden.length" class="acts">
            <button type="button" class="fold" @click="seeHidden = !seeHidden">{{ seeHidden ? "Don't show the hidden ones" : "Show the " + hidden.length + " hidden" }}</button>
          </div>
        </div>

        <div class="card">
          <div class="plate">Quick note</div>
          <p>Something annoyed you? Write it now, improve it later.</p>
          <select v-model="note.skill" aria-label="Which skill">
            <option value="other">I don't know which skill</option>
            <option v-for="name in shop.names" :value="name">{{ name }}</option>
          </select>
          <textarea v-model="note.text" rows="3" :placeholder="hint" :aria-label="hint"></textarea>
          <div class="acts">
            <button type="button" class="main" :disabled="note.busy" @click="keep">Keep it</button>
            <span class="soft">{{ note.message }}</span>
          </div>
          <p class="soft">Your notes are in {{ shop.file }}</p>
        </div>

      </div>
    </div>`,

  data: () => ({
    shop: null,      // the answer of GET /workshop: names, command, file, items
    ticked: [],      // ids of the ticked suggestions
    seeHidden: false,
    busy: false,
    message: "",
    copied: "Copy",
    hint: "For example: the log is too long when the build fails",
    note: { skill: "other", text: "", message: "", busy: false },
  }),

  computed: {
    // The state of a suggestion: " " to do, ">" picked, "x" hidden or done.
    items() { return this.shop ? this.shop.items : []; },
    open() { return this.items.filter(item => item.state !== "x"); },
    hidden() { return this.items.filter(item => item.state === "x"); },
    picked() { return this.open.filter(item => item.state === ">").length; },
    votes() { return this.open.filter(item => item.skill === "dajare-humour" && /^(liked|fell flat): /.test(item.text)).length; },
    listed() { return this.seeHidden ? this.items : this.open; },
    number() { return this.ticked.length || ""; },
    // One group per skill, the longest first, then the hidden ones.
    groups() {
      const bySkill = {};
      for (const item of this.open) (bySkill[item.skill] ||= []).push(item);
      const groups = Object.entries(bySkill).sort((a, b) => b[1].length - a[1].length).map(([skill, items]) => ({
        name: (skill === "other" ? "Not tied to a skill" : skill) + (items.length > 1 ? " · " + items.length : ""),
        items,
      }));
      if (this.seeHidden && this.hidden.length) groups.push({ name: "Hidden or done", items: this.hidden });
      return groups;
    },
  },

  watch: {
    shown(now) { if (now) this.load(); },
    // What is no longer in the list can't stay ticked.
    listed(items) { this.ticked = this.ticked.filter(id => items.some(item => item.id === id)); },
  },

  created() { this.load(); },

  methods: {
    async load() {
      clearTimeout(this.timer);
      try {
        this.shop = await get("/workshop");
        this.$emit("found", this.shop ? this.open.length : null, this.votes);
      } catch { /* the top of the page says when the server is gone */ }
      clearTimeout(this.timer);
      this.timer = setTimeout(this.load, this.shown ? 5000 : 60000);
    },
    async save(body) {
      const code = await post("/workshop", body);
      await this.load();
      if (code === 200) return "";
      return code === 409 ? "The list has changed: look again." : "Not saved. Try again.";
    },
    async move(where) {
      this.busy = true;
      this.message = await this.save({ do: where, ids: this.ticked });
      if (!this.message) this.ticked = [];
      this.busy = false;
    },
    async keep() {
      if (!this.note.text.trim()) {
        this.note.message = "Write something first.";
        return;
      }
      this.note.busy = true;
      this.note.message = await this.save({ do: "note", skill: this.note.skill, text: this.note.text });
      if (!this.note.message) {
        this.note.text = "";
        this.note.message = "Kept.";
      }
      this.note.busy = false;
    },
    async copy() {
      try {
        await navigator.clipboard.writeText(this.shop.command);
        this.copied = "Copied";
      } catch {
        this.copied = "Select it";
      }
      setTimeout(() => { this.copied = "Copy"; }, 3000);
    },
    origin(item) {
      const day = new Date(item.when * 1000).toLocaleDateString(undefined, { day: "numeric", month: "short" });
      return (item.note ? "✍️ your note" : item.from.join(", ")) + " · " + day;
    },
  },
};
