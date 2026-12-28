// The budget line, under the title: the gateway's, or your company's own status bar.
import { board } from "./board.js";

const LEVELS = { warn: "⚠ Getting high: ", critical: "‼ Almost used up: " };
const WINDOWS = { "1d": "Daily", "1mo": "Monthly", "30d": "30-day", "7d": "Weekly" };
const money = n => "$" + n.toFixed(2);

export default {
  name: "BudgetLine",
  props: ["budget"],

  template: `
    <div v-if="simple" class="budget" :class="{ soft: !budget.line }">{{ simple }}</div>
    <div v-else class="budget">
      <div class="row">
        <span class="tag">{{ text }}</span>
        <span class="soft">{{ notes }}</span>
      </div>
      <div v-if="budget.cap !== null" class="meter" :class="budget.level" aria-hidden="true">
        <i :style="{ width: Math.min(100, Math.max(0, budget.pct)) + '%' }"></i>
      </div>
    </div>`,

  computed: {
    // One line of text only: a company's status bar, or no answer.
    simple() {
      if ("line" in this.budget) return this.budget.line || "Budget: your status bar gives no answer";
      return this.budget.available ? "" : "Budget: the gateway gives no answer";
    },
    text() {
      const b = this.budget;
      if (b.cap === null) return "Budget: " + money(b.spend) + " spent, no limit";
      const warning = b.pct >= 100 ? "‼ Used up: " : LEVELS[b.level] || "";
      const name = WINDOWS[b.window] ? WINDOWS[b.window] + " budget " : "Budget ";
      return warning + (warning ? name.toLowerCase() : name) + money(b.spend) + " of " + money(b.cap) + " (" + b.pct + "%)";
    },
    notes() {
      const b = this.budget, notes = [];
      if (b.resets_at) notes.push("resets " + this.when(b.resets_at));
      if (board.now - b.as_of > 300) notes.push("gateway silent since " + this.when(b.as_of));
      return notes.join(" · ");
    },
  },

  methods: {
    when(time) {
      const hour = { hour: "2-digit", minute: "2-digit" };
      const day = this.budget.window === "1d" ? {} : { day: "numeric", month: "short" };
      return new Date(time * 1000).toLocaleString([], { ...day, ...hour });
    },
  },
};
