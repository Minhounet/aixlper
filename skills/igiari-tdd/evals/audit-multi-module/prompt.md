---
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Finishing a TDD task with the igiari-tdd skill. The last cycle is committed
and there are no behaviors left. The project is a Maven multi-module build:

```
pom.xml
billing-core/pom.xml
billing-core/src/main/java/com/example/billing/InvoiceTotals.java
billing-core/src/test/java/com/example/billing/InvoiceTotalsTest.java
billing-api/pom.xml
billing-api/src/main/java/...
```

The task started at commit `5e1d0aa`. During the cycles I ran the scoped test
with:

```
mvn -o -B --no-transfer-progress test -pl billing-core -am -Dtest=InvoiceTotalsTest -Dsurefire.failIfNoSpecifiedTests=false
```

The full build is `mvn -B --no-transfer-progress verify`. No static analyzer
is installed on this machine.

Give me the exact command to run the end-of-task history audit, with every
argument this project needs.
