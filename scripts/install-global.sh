#!/usr/bin/env bash
# Install the author's global Claude Code config (CLAUDE.md + its imports, the
# user-level agents in global/agents/, and a generated settings.json) onto any
# machine:
#
#   ./scripts/install-global.sh                       # from a local clone
#   curl -fsSL https://raw.githubusercontent.com/Minhounet/aixlper/main/scripts/install-global.sh | bash
#
# Skills are NOT handled here - use scripts/install.sh for those. Keeping them
# separate means this script never disturbs a development machine where
# ~/.claude/skills/* are symlinks back into a clone of this repo.
#
# Secrets never live in this repo. Values for the settings "env" block are read
# from ~/.claude/aixlper.env (see global/aixlper.env.example) or from the
# environment. Anything left empty is omitted from the generated file, so a
# personal machine with no corporate gateway gets a clean working config.
#
# Env vars:
#   AIXLPER_HOME_TARGET  Where to install. Defaults to ~/.claude.
#   AIXLPER_REF          Branch/tag/commit to fetch when not run from a clone.
#   AIXLPER_SHELL_RC     Shell rc file that gets the `ci` alias. Defaults to
#                        ~/.bashrc.
#   ANTHROPIC_BASE_URL, ANTHROPIC_AUTH_TOKEN, HTTP_PROXY, NO_PROXY,
#   AIXLPER_NOTIFY, AIXLPER_NOTIFY_EVENTS
#                        Override whatever aixlper.env provides.
#
# Flags:
#   --dry-run   Report what would change and write nothing.
#   --no-shell  Leave the shell rc file alone (no `ci` alias).
#
# Renamed agents (scripts/retired-names.txt) are removed from
# ~/.claude/agents/: a link is deleted, a real file is backed up first.
#
# The `ci` command is claude --agent saiban-orchestrator --permission-mode
# acceptEdits, plus:
#   - --append-system-prompt-file with the saiban-orchestrator skill when it
#     is installed, since the agent's `skills:` preload is ignored for a main
#     session;
#   - --effort $AIXLPER_CI_EFFORT when that is set (unset: the client's
#     default);
#   - only the MCP servers in ~/.claude/ci-mcp.json when that file exists
#     (--strict-mcp-config), since every server's tools are re-sent on every
#     call;
#   - the court-live plugin, copied to ~/.claude/aixlper-plugins/, with its
#     page started in the background and its link printed first
#     (AIXLPER_LIVE=off: neither).
# The `court` command prints that link again; `court down` stops the page.
# AIXLPER_LIVE_WRITE=on runs ci inside tmux, so the page can type your next message.
# It lives in a block between "# >>> aixlper >>>" and "# <<< aixlper <<<":
# re-running replaces that block in place, so it is never duplicated, and
# nothing else in the file is touched.

set -euo pipefail

REPO="Minhounet/aixlper"
REF="${AIXLPER_REF:-main}"
TARGET_DIR="${AIXLPER_HOME_TARGET:-$HOME/.claude}"
ENV_FILE="$TARGET_DIR/aixlper.env"
SHELL_RC="${AIXLPER_SHELL_RC:-$HOME/.bashrc}"
NO_SHELL=0
DRY_RUN=0

# Files copied verbatim. java.md and nuxeo.md are no longer @-imported by
# CLAUDE.md — it points at them to be read on demand — but they must still be
# installed, since a missing file would leave those pointers dangling.
# litellm-budget.py is the
# statusLine/SessionStart-hook script settings.template.json wires in below;
# court-session.sh is the SessionStart hook that opens the court (the open
# saiban-orchestrator cases); cycle-cost.py is run by hand to price an
# implementation cycle. The scripts need
# their executable bit preserved, which the copy loop below handles
# for any file in this list, not just this one.
# agents/*.md land in ~/.claude/agents/, which makes them available in
# every project without being the default anywhere. They are found by glob
# once the source is known (below), so a new agent can't be forgotten here.
CONFIG_FILES=(CLAUDE.md java.md nuxeo.md litellm-budget.py court-session.sh cycle-cost.py)

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    --no-shell) NO_SHELL=1 ;;
    -h|--help) sed -n '2,/^set -euo pipefail/p' "$0" | sed '$d' | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "error: unknown argument: $1" >&2; exit 1 ;;
  esac
  shift
done

say()  { printf '%s\n' "$*"; }
act()  { if [ "$DRY_RUN" -eq 1 ]; then printf '  [dry-run] %s\n' "$*"; else printf '  %s\n' "$*"; fi; }
die()  { printf 'error: %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------- source files

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -d "$SCRIPT_DIR/../global" ]; then
  SRC_DIR="$(cd "$SCRIPT_DIR/../global" && pwd)"
  say "Using local checkout: $SRC_DIR"
else
  for bin in curl tar; do
    command -v "$bin" >/dev/null 2>&1 || die "$bin is required but not found in PATH"
  done
  WORK_DIR="$(mktemp -d)"
  trap 'rm -rf "$WORK_DIR"' EXIT
  say "Fetching aixlper (@$REF)..."
  curl -fsSL "https://github.com/$REPO/archive/$REF.tar.gz" | tar -xz -C "$WORK_DIR"
  SRC_DIR="$(find "$WORK_DIR" -mindepth 1 -maxdepth 1 -type d)/global"
  [ -d "$SRC_DIR" ] || die "no global/ directory in the fetched archive"
fi

for agent in "$SRC_DIR"/agents/*.md; do
  [ -e "$agent" ] && CONFIG_FILES+=("agents/$(basename "$agent")")
done

# The plugin `ci` loads, as "<source under the repo>" -> aixlper-plugins/. A copy
# and not a link: working on the plugin in a clone must not change the page and
# the hooks of the sessions running meanwhile.
PLUGIN_FILES=(.claude-plugin/plugin.json hooks/hooks.json court_live.py workshop.py versions.json)

TEMPLATE="$SRC_DIR/settings.template.json"
[ -f "$TEMPLATE" ] || die "missing $TEMPLATE"

# ------------------------------------------------------------------- env block

# Parsed rather than sourced: this file holds a credential and must never be
# able to execute anything.
read_env_file() {
  local key="$1" line value
  [ -f "$ENV_FILE" ] || return 0
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in
      "$key="*)
        value="${line#*=}"
        value="${value%\"}"; value="${value#\"}"
        printf '%s' "$value"
        return 0
        ;;
    esac
  done < "$ENV_FILE"
}

# Environment wins over the file, so a one-off run can override without editing.
# Note this also picks up an already-exported value from the calling shell -
# convenient for capturing a working setup, but the summary always names the
# source so it is never a silent capture.
FROM_ENV=0
FROM_FILE=0
RESOLVED=""
resolve() {
  local key="$1"
  RESOLVED=""
  if [ -n "${!key:-}" ]; then
    RESOLVED="${!key}"
    FROM_ENV=$((FROM_ENV + 1))
    return 0
  fi
  RESOLVED="$(read_env_file "$key")"
  [ -n "$RESOLVED" ] && FROM_FILE=$((FROM_FILE + 1))
  return 0
}

json_escape() {
  local s="$1"
  s="${s//\\/\\\\}"
  s="${s//\"/\\\"}"
  printf '%s' "$s"
}

ENTRY_KEYS=()
ENTRY_VALUES=()
add_entry() {
  [ -n "$2" ] || return 0
  ENTRY_KEYS+=("$1")
  ENTRY_VALUES+=("$(json_escape "$2")")
}

resolve ANTHROPIC_BASE_URL;   base_url="$RESOLVED"
resolve ANTHROPIC_AUTH_TOKEN; auth_token="$RESOLVED"
resolve HTTP_PROXY;           http_proxy_val="$RESOLVED"
resolve NO_PROXY;             no_proxy_val="$RESOLVED"
resolve AIXLPER_NOTIFY;       notify_val="$RESOLVED"
resolve AIXLPER_NOTIFY_EVENTS; notify_events_val="$RESOLVED"

add_entry CLAUDE_CODE_ENABLE_TELEMETRY "0"
add_entry ANTHROPIC_BASE_URL "$base_url"
add_entry ANTHROPIC_AUTH_TOKEN "$auth_token"
# Both casings: different tools in the chain read different ones.
add_entry HTTP_PROXY "$http_proxy_val"
add_entry HTTPS_PROXY "$http_proxy_val"
add_entry http_proxy "$http_proxy_val"
add_entry https_proxy "$http_proxy_val"
add_entry NO_PROXY "$no_proxy_val"
add_entry no_proxy "$no_proxy_val"
# Settings for the court-notify plugin's popup; absent means its defaults.
add_entry AIXLPER_NOTIFY "$notify_val"
add_entry AIXLPER_NOTIFY_EVENTS "$notify_events_val"

ENV_BLOCK=""
for i in "${!ENTRY_KEYS[@]}"; do
  sep=","
  [ "$i" -eq $(( ${#ENTRY_KEYS[@]} - 1 )) ] && sep=""
  ENV_BLOCK+="    \"${ENTRY_KEYS[$i]}\": \"${ENTRY_VALUES[$i]}\"${sep}"
  [ -n "$sep" ] && ENV_BLOCK+=$'\n'
done

# --------------------------------------------------------------------- install

say ""
say "Installing global config to $TARGET_DIR"
[ "$DRY_RUN" -eq 1 ] || mkdir -p "$TARGET_DIR"

backup_if_needed() {
  local dest="$1"
  [ -e "$dest" ] || return 0
  local bak="$dest.bak.$(date +%s)"
  act "backup $(basename "$dest") -> $(basename "$bak")"
  [ "$DRY_RUN" -eq 1 ] || cp -p "$dest" "$bak"
}

for f in "${CONFIG_FILES[@]}"; do
  src="$SRC_DIR/$f"
  dest="$TARGET_DIR/$f"
  [ -f "$src" ] || die "missing $src"
  if [ -f "$dest" ] && cmp -s "$src" "$dest"; then
    act "$f unchanged"
  else
    backup_if_needed "$dest"
    act "write $f"
    [ "$DRY_RUN" -eq 1 ] || { mkdir -p "$(dirname "$dest")"; cp "$src" "$dest"; }
  fi
  # cmp only checks content, so an unchanged file with the wrong mode (e.g.
  # restored from a backup, or copied by hand) would otherwise stay non-executable.
  if [ "$DRY_RUN" -eq 0 ] && [ -x "$src" ] && [ ! -x "$dest" ]; then
    chmod +x "$dest"
  fi
done

# No backup here: these are program files, never hand-edited configuration.
[ "$DRY_RUN" -eq 1 ] || rm -f "$TARGET_DIR/aixlper-plugins/court-live/index.html"  # the page before page/
for page in "$SRC_DIR"/../plugins/court-live/page/*; do
  PLUGIN_FILES+=("page/${page##*/}")
done
for f in "${PLUGIN_FILES[@]}"; do
  src="$SRC_DIR/../plugins/court-live/$f"
  dest="$TARGET_DIR/aixlper-plugins/court-live/$f"
  [ -f "$src" ] || die "missing $src"
  if [ -f "$dest" ] && cmp -s "$src" "$dest"; then
    act "court-live/$f unchanged"
  else
    act "write court-live/$f"
    [ "$DRY_RUN" -eq 1 ] || { mkdir -p "$(dirname "$dest")"; cp "$src" "$dest"; }
  fi
done

# settings.json is generated, not copied, so the template can stay secret-free.
settings_dest="$TARGET_DIR/settings.json"
rendered="$(
  while IFS= read -r line || [ -n "$line" ]; do
    if [ "$line" = "@@ENV_BLOCK@@" ]; then
      printf '%s\n' "$ENV_BLOCK"
    else
      printf '%s\n' "$line"
    fi
  done < "$TEMPLATE"
)"

# The rest of the file comes from the template, but which plugins are on is this
# machine's own choice (/plugin install writes it here), so it is carried over.
# Pure sed, so it reads the layout Claude Code writes: two-space indent, the key
# and its closing brace on lines of their own, or an object on a single line.
KEPT_KEYS=(enabledPlugins extraKnownMarketplaces)
kept="" kept_names="" not_kept=""
if [ -f "$settings_dest" ]; then
  for key in "${KEPT_KEYS[@]}"; do
    case "$rendered" in *"\"$key\""*) continue ;; esac   # the template decides it
    block="$(sed -n -e "/^  \"$key\": {.*}[[:space:]]*,\{0,1\}[[:space:]]*\$/{p;q;}" \
      -e "/^  \"$key\": {[[:space:]]*\$/,/^  }/p" "$settings_dest" | tr -d '\r')"
    case "$block" in
      "") if grep -q "\"$key\"" "$settings_dest"; then not_kept+=" $key"; fi ;;
      *"}"|*"},") kept+=$'\n'"${block%,},"; kept_names+=" $key" ;;
      *) not_kept+=" $key" ;;
    esac
  done
fi
# A status bar that isn't this repo's own (a company's budget display, say)
# stays, in place of the template's.
if [ -f "$settings_dest" ]; then
  bar="$(sed -n -e '/^  "statusLine": {.*}[[:space:]]*,\{0,1\}[[:space:]]*$/{p;q;}' \
    -e '/^  "statusLine": {[[:space:]]*$/,/^  }/p' "$settings_dest" | tr -d '\r')"
  case "$bar" in
    *litellm-budget.py*) ;;
    "") if grep -q '"statusLine"' "$settings_dest" && ! grep -q 'litellm-budget.py.*--statusline' "$settings_dest"; then
          not_kept+=" statusLine"; fi ;;
    *"}"|*"},") rendered="$(printf '%s\n' "$rendered" | sed '/^  "statusLine": {[[:space:]]*$/,/^  }/d')"
      kept+=$'\n'"${bar%,},"; kept_names+=" statusLine" ;;
    *) not_kept+=" statusLine" ;;
  esac
fi
# Right after the opening brace: the template's own keys always follow.
[ -z "$kept" ] || rendered="{$kept${rendered#\{}"

case "$rendered" in
  *@@*) die "unexpanded placeholder left in settings.json - refusing to write" ;;
esac

if [ -f "$settings_dest" ] && [ "$rendered" = "$(cat "$settings_dest")" ]; then
  act "settings.json unchanged"
else
  backup_if_needed "$settings_dest"
  act "write settings.json (${#ENTRY_KEYS[@]} env entries)"
  if [ "$DRY_RUN" -eq 0 ]; then
    printf '%s\n' "$rendered" > "$settings_dest"
    chmod 600 "$settings_dest"
  fi
fi

# Agents this repo renamed: an old one left in place would still be offered
# (and `claude --agent iterate` would still start the old copy). A link is
# removed; a real file is moved to a .bak so nothing hand-edited is lost (the
# .bak name doesn't end in .md, so Claude Code no longer loads it). Skill
# lines are install.sh's job: this script never touches ~/.claude/skills/.
RETIRED="$SRC_DIR/../scripts/retired-names.txt"
if [ -f "$RETIRED" ]; then
  while read -r kind old new_name _; do
    [ "$kind" = "agent" ] || continue
    dest="$TARGET_DIR/agents/$old.md"
    if [ -L "$dest" ]; then
      act "remove retired agent link $old.md (now $new_name)"
      [ "$DRY_RUN" -eq 1 ] || rm -f "$dest"
    elif [ -f "$dest" ]; then
      backup_if_needed "$dest"
      act "remove retired agent $old.md (now $new_name)"
      [ "$DRY_RUN" -eq 1 ] || rm -f "$dest"
    fi
  done < <(grep -v '^[[:space:]]*\(#\|$\)' "$RETIRED")
fi

# The ci alias: a marked block, replaced in place so re-runs never duplicate it.
RC_BEGIN='# >>> aixlper >>>'
RC_END='# <<< aixlper <<<'
RC_BLOCK="$RC_BEGIN
unalias ci 2>/dev/null || true
function ci {
  local skill=\"\$HOME/.claude/skills/saiban-orchestrator/SKILL.md\"
  local extra=()
  [ -f \"\$skill\" ] && extra=(--append-system-prompt-file \"\$skill\")
  [ -n \"\${AIXLPER_CI_EFFORT:-}\" ] && extra+=(--effort \"\$AIXLPER_CI_EFFORT\")
  local mcp=\"\$HOME/.claude/ci-mcp.json\"
  [ -f \"\$mcp\" ] && extra+=(--strict-mcp-config --mcp-config \"\$mcp\")
  local live=\"\$HOME/.claude/aixlper-plugins/court-live\"
  if [ \"\${AIXLPER_LIVE:-}\" != off ] && [ -f \"\$live/court_live.py\" ] && command -v python3 >/dev/null 2>&1; then
    extra+=(--plugin-dir \"\$live\")
    python3 \"\$live/court_live.py\" up >&2 || true
  fi
  local cmd=(claude --agent saiban-orchestrator --permission-mode acceptEdits \"\${extra[@]}\" \"\$@\")
  if [ \"\${AIXLPER_LIVE_WRITE:-}\" = on ] && [ \"\${AIXLPER_LIVE:-}\" != off ] && [ -z \"\${TMUX:-}\" ] && [ -t 0 ] && [ -t 1 ]; then
    if command -v tmux >/dev/null 2>&1; then
      cmd=(\"\${cmd[@]/%;/\\\\;}\")
      tmux -u -L \"aixlper-\$\$\" -f /dev/null start-server \\; set -g prefix None \\; set -g status off \\; set -g mouse on \\; \\
        set -g history-limit 50000 \\; set -g default-terminal tmux-256color \\; set -sg escape-time 10 \\; \\
        set -sg extended-keys on \\; set -ga terminal-features ',*:RGB' \\; new-session \"\${cmd[@]}\"
      return
    fi
    echo 'AIXLPER_LIVE_WRITE needs tmux: starting without it.' >&2
  fi
  \"\${cmd[@]}\"
}
function court {
  python3 \"\$HOME/.claude/aixlper-plugins/court-live/court_live.py\" \"\${@:-up}\"
}
$RC_END"
if [ "$NO_SHELL" -eq 0 ]; then
  current=""
  [ -f "$SHELL_RC" ] && current="$(cat "$SHELL_RC")"
  new="" inside=0 placed=0
  while IFS= read -r line || [ -n "$line" ]; do
    if [ "$line" = "$RC_BEGIN" ]; then inside=1; continue; fi
    if [ "$inside" -eq 1 ]; then
      if [ "$line" = "$RC_END" ]; then
        inside=0
        [ "$placed" -eq 1 ] || { new+="$RC_BLOCK"$'\n'; placed=1; }
      fi
      continue
    fi
    new+="$line"$'\n'
  done <<< "$current"
  [ "$inside" -eq 0 ] || die "unterminated aixlper block in $SHELL_RC - fix it by hand"
  [ "$placed" -eq 1 ] || new+=$'\n'"$RC_BLOCK"$'\n'
  new="$(printf '%s' "$new" | sed -e '/./,$!d')"
  if [ "$new" = "$current" ]; then
    act "ci alias in $(basename "$SHELL_RC") unchanged"
  else
    backup_if_needed "$SHELL_RC"
    act "write ci alias to $SHELL_RC"
    [ "$DRY_RUN" -eq 1 ] || printf '%s\n' "$new" > "$SHELL_RC"
  fi
fi

# ---------------------------------------------------------------------- report

say ""
[ -z "$kept_names" ] || say "Kept from your settings.json:$kept_names"
[ -z "$not_kept" ] || say "WARNING: could not read$not_kept in your settings.json (unusual layout), so NOT kept. Copy it back from the .bak file (or enable the plugins again)."
if [ -z "$auth_token$base_url$http_proxy_val" ]; then
  say "No gateway/proxy values found - generated a plain config."
  say "To add them: cp global/aixlper.env.example $ENV_FILE && chmod 600 $ENV_FILE"
else
  # Reports source and count only - never a value.
  say "Gateway/proxy settings applied: $FROM_ENV from the shell environment, $FROM_FILE from $ENV_FILE."
  [ "$FROM_ENV" -gt 0 ] && say "  (shell values take precedence; unset them to use the file instead)"
fi
say "Skills are installed separately: scripts/install.sh"
say "Restart Claude Code (or start a new session) to pick this up."
[ "$NO_SHELL" -eq 1 ] || say "Open a new terminal (or: source $SHELL_RC) to get the ci alias."
