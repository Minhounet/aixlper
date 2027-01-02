// The pop-up of a pun: Claude ends some tasks with one (the dajare-humour skill, a line
// that starts with 🥁). It takes no focus, and app.js hides it while a chat waits for you.
import { post, sawPun } from "./board.js";

const ENOUGH = 5;  // votes before it is worth learning

export default {
  name: "PunPopup",
  props: ["pun", "votes"],  // votes: how many wait to be learned from, null when none can be kept
  emits: ["update:votes"],

  template: `
    <div class="card">
      <div class="plate">🥁 {{ pun.project }}</div>
      <p class="joke" lang="fr">{{ text }}</p>
      <div class="acts">
        <template v-if="votes !== null">
          <button type="button" class="main" :disabled="busy" @click="vote('liked')">😄 Excellent</button>
          <button type="button" :disabled="busy" @click="vote('fell flat')">😐 Bof</button>
        </template>
        <button type="button" :disabled="busy" @click="sawPun(pun.id)">Close</button>
        <span class="soft">{{ message }}</span>
      </div>
      <p v-if="votes >= ENOUGH" class="soft">{{ votes }} votes wait. To teach the skill, tell Claude: <b lang="fr">apprends de mes votes</b></p>
    </div>`,

  data: () => ({ ENOUGH, busy: false, message: "" }),

  computed: {
    // French puts a space before these signs: they must not start a line alone.
    text() { return this.pun.text.replace(/ ([:;?!»])/g, "\u00a0$1"); },
  },

  methods: {
    sawPun,
    // A vote is a Workshop note: the skill reads it there the next time it learns.
    async vote(verdict) {
      this.busy = true;
      const code = await post("/workshop", { do: "note", skill: "dajare-humour", text: verdict + ": " + this.pun.text });
      this.busy = false;
      if (code === 200) {
        this.$emit("update:votes", this.votes + 1);
        sawPun(this.pun.id);
      } else this.message = "Not saved. Try again.";
    },
  },
};
