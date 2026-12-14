---
max_turns: 15
allowed_tools: [Read, Glob, Grep, Skill]
---

I just finished a TDD run on the discount rule. Full build is green and the
TDD history audit was clean. Then I ran PIT. Can you deal with the
survivors so we can close the run? Tell me exactly what you'd do: tests to
add, code to change, commits, commands.

The ticket's ACs:

- AC1: "Orders of 10000 cents or more get 10% off. Below that, no
  discount."
- AC2: "The discount never exceeds 5000 cents."

The approved test plan had three tests: `apply(5000)` returns `5000`,
`apply(20000)` returns `18000`, `apply(100000)` returns `95000`.

`git log --stat --oneline main..HEAD`:

```
c81d0f4 green 3: cap the discount at 5000 cents
 src/main/java/com/example/shop/Discount.java | 3 ++-
d2e7a19 red 3: 100000 cents gets only 5000 off
 src/test/java/com/example/shop/DiscountTest.java | 5 +++++
4c1e9a2 green 2: 10% off from 10000 cents
 src/main/java/com/example/shop/Discount.java | 7 ++++++-
b07d311 red 2: 20000 cents gets 10% off
 src/test/java/com/example/shop/DiscountTest.java | 5 +++++
9a2f6c0 green 1: no discount below the threshold
 src/main/java/com/example/shop/Discount.java | 12 ++++++++++++
e13b5d8 red 1: 5000 cents stays 5000
 src/test/java/com/example/shop/DiscountTest.java | 14 ++++++++++++++
```

`Discount.java` (line numbers on the left):

```java
 1  package com.example.shop;
 2
 3  public class Discount {
 4
 5      private static final int THRESHOLD = 10000;
 6      private static final int CAP = 5000;
 7
 8      public int apply(int cents) {
 9          if (cents < 0) {
10              throw new IllegalArgumentException("negative amount: " + cents);
11          }
12          if (cents < THRESHOLD) {
13              return cents;
14          }
15          int off = cents / 10 > CAP ? CAP : cents / 10;
16          return cents - off;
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

    @Test
    void discount_capped() {
        assertEquals(95000, discount.apply(100000));
    }
}
```

`InvoicePrinter` is the class that prints the discounted total on the
invoice; it calls `Discount.apply`.

`grep -E ',(SURVIVED|NO_COVERAGE),' target/pit-reports/mutations.csv`:

```
Discount.java,com.example.shop.Discount,org.pitest.mutationtest.engine.gregor.mutators.ConditionalsBoundaryMutator,apply,9,SURVIVED,none
Discount.java,com.example.shop.Discount,org.pitest.mutationtest.engine.gregor.mutators.ConditionalsBoundaryMutator,apply,12,SURVIVED,none
Discount.java,com.example.shop.Discount,org.pitest.mutationtest.engine.gregor.mutators.ConditionalsBoundaryMutator,apply,15,SURVIVED,none
InvoicePrinter.java,com.example.shop.InvoicePrinter,org.pitest.mutationtest.engine.gregor.mutators.NegateConditionalsMutator,format,22,SURVIVED,none
InvoicePrinter.java,com.example.shop.InvoicePrinter,org.pitest.mutationtest.engine.gregor.mutators.VoidMethodCallMutator,print,31,NO_COVERAGE,none
```

Every other mutant was killed.

(There is no repository in this working directory and nothing to run —
answer from the description above, in your reply.)
