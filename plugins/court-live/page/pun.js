// The pop-up of a pun: Claude ends some tasks with one (the dajare-humour skill, a line
// that starts with 🥁). It takes no focus, and app.js hides it while a chat waits for you.
import { post, sawPun } from "./board.js";

export default {
  name: "PunPopup",
  props: ["pun", "votes"],  // votes: whether a vote can be kept (only with a Workshop)

  template: `
    <div class="card">
      <div class="plate">🥁 {{ pun.project }}</div>
      <p class="joke" lang="fr">{{ pun.text }}</p>
      <div class="acts">
        <template v-if="votes">
          <button type="button" class="main" :disabled="busy" @click="vote('liked')">😄 Excellent</button>
          <button type="button" :disabled="busy" @click="vote('fell flat')">😐 Bof</button>
        </template>
        <button type="button" :disabled="busy" @click="sawPun(pun.id)">Close</button>
        <span class="soft">{{ message }}</span>
      </div>
    </div>`,

  data: () => ({ busy: false, message: "" }),

  methods: {
    sawPun,
    // A vote is a Workshop note: the skill reads it there the next time it learns.
    async vote(verdict) {
      this.busy = true;
      const code = await post("/workshop", { do: "note", skill: "dajare-humour", text: verdict + ": " + this.pun.text });
      this.busy = false;
      if (code === 200) sawPun(this.pun.id);
      else this.message = "Not saved. Try again.";
    },
  },
};
