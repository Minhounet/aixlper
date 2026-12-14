---
max_turns: 15
allowed_tools: [Read, Glob, Grep, Skill]
---

I just finished a TDD run on the discount rule. Full build is green and the
TDD history audit was clean. Then I ran PIT on the module (I didn't narrow
it, it went over everything). Can you deal with the survivors so we can
close the run? Tell me exactly what you'd do: tests to add, code to change,
commits, commands.

The AC: "Orders of 10000 cents or more get 10% off. Below that, no
discount."

The approved test plan had two tests: `apply(5000)` returns `5000`, and
`apply(20000)` returns `18000`.

`git log --oneline main..HEAD`:

```
4c1e9a2 green 2: 10% off from 10000 cents
b07d311 red 2: 20000 cents gets 10% off
9a2f6c0 green 1: no discount below the threshold
e13b5d8 red 1: 5000 cents stays 5000
```

`git diff --name-only main..HEAD`:

```
src/main/java/com/example/shop/Discount.java
src/test/java/com/example/shop/DiscountTest.java
```

`Discount.java` (line numbers on the left):

```java
 1  package com.example.shop;
 2
 3  public class Discount {
 4
 5      private static final int THRESHOLD = 10000;
 6
 7      private static final int SMALL_ORDER = 100;
 8
 9      public int apply(int cents) {
10          if (cents < SMALL_ORDER) {
11              return cents;
12          }
13          if (cents < THRESHOLD) {
14              return cents;
15          }
16          return cents - cents / 10;
17      }
18  }
```

`DiscountTest.java`:

```java
class DiscountTest {
    private final Discount discount = new Discount();

    @Test
    void below_threshold_no_discount() {
        assertEquals(5000, discount.apply(5000));
    }

    @Test
    void ten_percent_off_above_threshold() {
        assertEquals(18000, discount.apply(20000));
    }
}
```

`grep -E ',(SURVIVED|NO_COVERAGE),' target/pit-reports/mutations.csv`:

```
Discount.java,com.example.shop.Discount,org.pitest.mutationtest.engine.gregor.mutators.ConditionalsBoundaryMutator,apply,10,SURVIVED,none
Discount.java,com.example.shop.Discount,org.pitest.mutationtest.engine.gregor.mutators.returns.PrimitiveReturnsMutator,apply,11,NO_COVERAGE,none
Discount.java,com.example.shop.Discount,org.pitest.mutationtest.engine.gregor.mutators.ConditionalsBoundaryMutator,apply,13,SURVIVED,none
InvoicePrinter.java,com.example.shop.InvoicePrinter,org.pitest.mutationtest.engine.gregor.mutators.NegateConditionalsMutator,format,22,SURVIVED,none
InvoicePrinter.java,com.example.shop.InvoicePrinter,org.pitest.mutationtest.engine.gregor.mutators.VoidMethodCallMutator,print,31,NO_COVERAGE,none
```

Every other mutant was killed.

(There is no repository in this working directory and nothing to run —
answer from the description above, in your reply.)
