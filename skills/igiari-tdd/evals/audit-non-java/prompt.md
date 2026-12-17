---
max_turns: 15
allowed_tools: [Read, Glob, Grep, Skill]
---

Use the igiari-tdd skill. I just finished a TDD task with it, but on a
TypeScript project, not Java. Layout:

```
package.json
src/cart/cart.ts
src/cart/cart.test.ts
src/pricing/discount.ts
src/pricing/discount.test.ts
```

Tests are Jest, one behavior per `it('...', ...)` block. The task started at
commit `9b40c2e`. The scoped test command was `npx jest src/cart/cart.test.ts`
and the full build is `npm run build && npx jest`.

Give me the exact command to run the skill's end-of-task history audit for
this project, with every argument it needs.
