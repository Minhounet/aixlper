# Nuxeo server in a container

Read this when the project is a Nuxeo addon or package (`nuxeo-*`
dependencies, a `*-package` module with `package.xml`, or a `Nuxeo-Component`
manifest entry), or a Nuxeo Studio project (Designer or Modeler), and it
should run on a local Nuxeo server in a container.

## Status: written from the author's setup, not yet checked here

This file comes from a working local stack: Podman rootless on WSL2,
`podman-compose`, a Nuxeo LTS base image with Studio and marketplace
packages, and a project with several addon modules. Names below are generic
(`myapp`, `com.example`). The stack has not been run from this repo, and
Podman is not installed in this environment. Treat the commands as the
author's proven steps, and confirm them on the first run. The Studio section
was described by the author in conversation, separately from the files.

**If the project already has a container setup** (a compose file plus a
`manager.sh` or `dev-deploy.sh`), follow it to build and start. The
project's files win over this reference, except for the readiness check in
"Verify it came up", which still runs after the project's start command.
Anything neither covers must not be filled from memory: ask.

**The concrete files** from that setup, genericized and unverified, are in
`nuxeo-podman/`. Read its `README.md` first, then only the file you need:
the compose stack, `manager.sh`, `build-local.sh`, `dev-deploy.sh`, the
per-developer config, and the human setup guide.

## Nuxeo Studio projects: Designer and Modeler

A Studio project has two halves, and they reach the running server in two
different ways. Know which half a change belongs to before making it.

- **Studio Designer (Web UI: elements, layouts, pages).** The way to work:
  a git clone of the Studio project, synced into the container through a
  Podman volume. The author found this very effective in real UI work:
  each edit is live after a page reload, and git gives the history and the
  per-file commits that Studio's own editor doesn't. Prefer it to any
  rebuild-per-change loop; if the project has no such sync yet, propose
  setting it up before the first check rather than working around it. A
  file changed locally is what the server serves — **until the next image rebuild or container recreate,
  which replaces the volume's contents with whatever the last build
  produced and silently reverts any edit not yet in that build.** So a
  Designer change is an ordinary file edit between recreates: edit it in
  the local project, reload the page, run the check, and re-check it again
  after any later rebuild/recreate before trusting it is still live. No
  image rebuild, no restart needed for the edit itself.
- **Studio Modeler (document types, schemas, vocabularies, automation,
  other configuration).** Its history is owned by Studio itself; there is no
  git you control outside it. So a Modeler change is never made by editing
  files: the user makes it in Studio, then deploys it with Studio's **hot
  reload**. Your part is to say exactly what to change in Modeler and why,
  wait until the user says it is hot-reloaded, then check the app is up and
  run the check again. Never edit Modeler's generated output in the volume or
  the repo: the next hot reload overwrites it, and Studio never sees it.
  A hot reload does not load a Studio search-index mapping contribution: the
  log shows `ERROR ... Resource file cannot be found: .../<project>-opensearch1-mapping.json`
  and the field is missing from the index. A mapping change needs a server
  restart. An index that already exists keeps its old mapping either way, so
  check the live mapping (`GET <index>/_mapping`) for the field, and if it is
  missing, update the mapping and re-index the documents that carry it
  (`update_by_query`). Say so in the report; the check for the AC runs only
  after that.

When a change needs both (a new document type and the page that shows it),
the Modeler half goes first: the Designer page can't be checked until its
type exists on the server.

Still to confirm on first real use: which folder of the local project the
volume maps, and how long a hot reload takes before the server answers.

## Container shape

- **Compose provider:** `podman-compose -f ./docker-compose.yaml`, not
  `podman compose`. See `SKILL.md` section 1 for the provider caveat.
- **Network anchor:** a `busybox` service runs `sleep infinity` and publishes
  every host port. Every other service sets `network_mode:
  "service:<anchor>"` and talks to the rest over `127.0.0.1`. Rootless
  Podman does not give each container its own IP the way Docker does here.
- **No `depends_on: condition: service_healthy`:** `podman-compose` ignores
  it. Ordering comes from a wait loop in the Nuxeo service's `command`, which
  polls each backend port with bash `/dev/tcp` and then runs
  `nuxeoctl console`. The author's loops have no timeout. In new work, add
  one, so a dead backend fails instead of hanging.
- **Image:** built by the project's build script under a fixed local tag
  (`myapp:local`). The start command checks the tag exists
  (`podman image inspect`) and stops with a pointer to the build if it does
  not.
- **Startup:** 2–5 minutes on first start, mostly OpenSearch. Nuxeo also
  creates its database tables and indexes on first start.

## Configuration: where a setting can go

Nuxeo reads its properties from `nuxeo.conf`. Environment variables in the
container do nothing on their own.

- **`NUXEOCONF` in the compose file** is the main configuration, as a JSON
  object. Values can be parameterised as `"${VAR:-default}"`, and compose
  fills them from the environment or from `.env`.
- **`conf.d/90-local.conf`**, mounted read-only, is for per-developer
  overrides. The entrypoint appends `conf.d/*` first and then applies
  `NUXEOCONF`, so **a `conf.d` file can add keys but cannot override a key
  that `NUXEOCONF` also sets.** To change one of those, make it a `${VAR}` in
  `NUXEOCONF` and set `VAR` in `.env`.
- **Config changes need a container recreate**, not a Nuxeo restart. The
  project's dev-deploy step restarts Nuxeo in place with the old
  configuration, so it does not pick up a changed `NUXEOCONF`.
- **Secrets:** a real credential goes in `.env` (gitignored), never in the
  compose file. The author's compose has dev-only passwords committed for a
  local stack. Those are acceptable for a local database, but not for real
  credentials, and not as a pattern to copy.

## Getting the addon into the running server

This is the one place where the main skill's "bind-mount the artifact"
rule (`SKILL.md` section 4) does not apply. The author's working loop copies
the jars into the server's `nxserver/bundles` and `nxserver/lib` in the
running container and restarts only Nuxeo. Kafka, Postgres and OpenSearch
stay up. The author has not said why this is copied rather than mounted, so
treat it as the proven way, not the only way.

1. **Build the module.** Maven is the default and the one used for release.
   A Gradle compile-only option is fine for dev speed. The project's script
   runs `mvn package -DskipTests`. That is the project's choice. The agent's
   own runs still follow `SKILL.md` section 5 and do not add `-DskipTests`
   on their own.
2. **Collect the module's own jars** from `target/` or `build/libs/`.
   Exclude `*-tests.jar`, `*-sources.jar` and `*-javadoc.jar`. **Never
   collect dependency jars this way.** Copy them into `bundles/`, and
   Nuxeo's own xerces or jackson end up duplicated and the server fails on a
   classloader clash.
3. **Stage third-party dependencies separately.** Copy the runtime scope
   into a staging directory outside `target/`, excluding the Nuxeo and
   project groups, then copy only an explicit list into `lib/`:

   ```bash
   mvn -q dependency:copy-dependencies -DincludeScope=runtime \
       -DexcludeGroupIds=org.nuxeo,com.example \
       -DoutputDirectory=<staging dir>
   ```

   Keep the list explicit. Auto-detecting "already provided by the server"
   fails, because the server ships unversioned jars (`el-api.jar`) that
   version-stripping heuristics cannot match. A missing entry fails loudly
   with `NoClassDefFoundError`. Add an entry each time the addon takes a new
   dependency. Why this matters: in a synchronous Nuxeo listener, an `Error`
   is not caught by the event service. It aborts the user operation that
   fired the event, such as a delete, and looks like a broken app.
4. **Copy the logging configuration** if the project has one, to the
   server's `lib/` directory.
5. **Restart Nuxeo:** `podman restart <nuxeo container>`.
6. **Wait for readiness** (see below), with a timeout.

**A container recreate discards the copied jars.** `podman restart` keeps
them, but `down` followed by `up` (which is what a `restart` command often
does) recreates the container from the image. After that, rerun the dev
loop. This is from reading the scripts; it has not been observed here.

## Services and volumes

- **Data volumes** are bind-backed named volumes (`driver_opts: type: none,
  o: bind`) pointing at directories under a host path. Create the directories
  before `up`. The project's start command does this with `mkdir -p`.
- **On WSL, keep data under the Linux home directory**, not `/mnt/c/`. Postgres
  fails on NTFS with "Operation not permitted". Read-only config mounts from
  `/mnt/c/` work fine.
- **The Nuxeo UI is editable from the host.** After start, the project makes
  `nuxeo.war` writable with `podman exec --user 0 ... chmod -R a+w`. The
  author's wait for `WEB-INF` has no timeout. Bound it.
- **Destroying data needs asking first.** Teardown with volume removal, or
  deleting host directories with `sudo rm -rf` (container-owned files need
  root), deletes the binary store, the database and the OpenSearch indices.
  Nuxeo Connect registration is stored in the data volume, so it is lost too.
  Ask before any of this. `SKILL.md` section 5 applies.
- **Image rebuild:** after purging the image, a rebuild does not require
  re-registering with Nuxeo Connect.

## Verify it came up

- **Ready signal:** the log line `Nuxeo Platform started`. Wait for it with a
  timeout. On timeout, or if the container exited, report failure and the
  last 50 log lines, filtered for `ERROR|Exception`
  (`podman logs --tail 50 <container>`).
- **Not checked:** an HTTP probe of the Nuxeo context path as a second
  readiness check. The author uses the log line.
- **Debugging:** a JDWP port is published (`address=*:<port>`). It is
  published only for local debugging.
- **Runtime log level:** the project may expose an automation operation that
  changes one logger's level without a restart. It resets on the next
  restart.

## Podman quirks

- **`podman logs -f` fails with a journald error** unless the default log
  driver is file-based. Set it once in `~/.config/containers/containers.conf`
  under `[containers]` as `log_driver = "k8s-file"`, then restart the stack.
  The Token self-audit in `SKILL.md` says never to stream logs with `-f`
  anyway. Use `--tail`.
- **`podman machine` on macOS and Windows** is not covered by this setup.
  Only the WSL2 rootless setup has been seen.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `NoClassDefFoundError` naming a class | A dependency missing from the `lib/` list (step 3 above) |
| Server fails after a deploy, `SchemaManager` or Tomcat refuses `/nuxeo` | A duplicated server library in `bundles/` (step 2) |
| A `conf.d` setting is ignored | The key is also in `NUXEOCONF`; parameterise it instead |
| Changed config has no effect | Container not recreated; a Nuxeo restart keeps the old config |
| Postgres "operation not permitted" | Data directory on NTFS (`/mnt/c/`) |
| Nuxeo waits for backends forever | A backend is down; check `podman ps` and that backend's logs |
| Jars gone after a restart | Container recreated; rerun the dev loop |

## What is not checked yet

- Anything with Docker instead of Podman, on this layout.
- How long a dev-loop restart takes, measured from the server log.
- An HTTP readiness probe in place of the log line.
- The `podman-docker-api.md` steps for this stack. Nothing here calls the
  Docker API directly.
