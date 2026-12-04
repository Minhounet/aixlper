#!/usr/bin/env bash
# notify.sh: Notification and Stop hook. A desktop popup when Claude needs
# you (a permission to grant, input awaited) or has finished its answer, so
# you can do something else while it works.
#
# Off unless you turn it on: not everyone wants popups.
#
#   AIXLPER_NOTIFY         off (default, also when unset), auto (pick the
#                          notifier for this machine), or force one of:
#                          wsl, macos, linux, bell.
#   AIXLPER_NOTIFY_EVENTS  Which hook events notify, comma or space separated.
#                          Default: Notification,Stop.
#
# Court style, like the saiban-orchestrator yells: "NOT SO FAST!" when Claude
# needs you, "Court adjourned." when it has finished. AIXLPER_NO_COURT=1 (the
# switch that also silences court-session.sh) gives plain titles instead.
#
# Set them in ~/.claude/aixlper.env and re-run scripts/install-global.sh (they
# land in settings.json's env), or export them in your shell.
#
# auto picks, in order:
#   wsl    WSL: a Windows toast through powershell.exe (the BurntToast module
#          when installed, otherwise the native WinRT toast, nothing to
#          install). Windows' Do not disturb holds every toast back.
#   macos  osascript "display notification".
#   linux  notify-send, when a graphical session is there.
#   bell   none of the above: a terminal bell, when a terminal is reachable.
#
# Usage, besides being run as a hook:
#   notify.sh --test    Send a test popup (auto when AIXLPER_NOTIFY is off).
#   notify.sh --which   Print the notifier auto or AIXLPER_NOTIFY would use.
#   notify.sh --help    This text.
#
# Never blocks Claude: the popup runs detached, and a missing notifier is a
# silent no-op. Pure bash + sed: no jq, as for the rest of global/.
set -uo pipefail

usage() { sed -n '2,/^set -uo pipefail/p' "$0" | sed '$d' | sed 's/^# \{0,1\}//'; }

is_wsl() {
  [ -n "${WSL_DISTRO_NAME:-}" ] || grep -qi microsoft /proc/version 2>/dev/null
}

detect() {
  if is_wsl && command -v powershell.exe >/dev/null 2>&1; then echo wsl
  elif [ "$(uname -s)" = Darwin ] && command -v osascript >/dev/null 2>&1; then echo macos
  elif command -v notify-send >/dev/null 2>&1 \
       && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then echo linux
  else echo bell
  fi
}

backend_for() {
  case "$1" in
    auto|on|1|true|yes) detect ;;
    wsl|macos|linux|bell) echo "$1" ;;
    *) echo off ;;
  esac
}

# Detached and fully redirected: the hook returns at once, the popup lives on.
detach() { (setsid "$@" </dev/null >/dev/null 2>&1 &) ; }

notify_wsl() {
  # Title and message reach PowerShell base64-encoded, never spliced in as text:
  # the base64 alphabet has no quote, so a message can't break or inject code,
  # and the command line stays ASCII. WSLENV would be cleaner but some distros
  # (podman-machine) don't pass it through. The text goes in as XML text
  # nodes, not into the XML string, so a "<" or "&" in it stays plain text.
  # The legacy tray balloon (Windows Forms) was dropped: Windows 11 may hide it.
  local t m ps
  t="$(printf '%s' "$1" | base64 | tr -d '\n')"
  m="$(printf '%s' "$2" | base64 | tr -d '\n')"
  ps="\$d={param(\$s)[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String(\$s))}
\$t=& \$d '$t'; \$m=& \$d '$m'
"'if (Get-Module -ListAvailable BurntToast) {
  Import-Module BurntToast; New-BurntToastNotification -Text $t,$m
} else {
  $id="{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"
  $N=[Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime]
  [Windows.Data.Xml.Dom.XmlDocument,Windows.Data.Xml.Dom.XmlDocument,ContentType=WindowsRuntime] > $null
  $x=New-Object Windows.Data.Xml.Dom.XmlDocument
  $x.LoadXml("<toast><visual><binding template=""ToastGeneric""><text/><text/></binding></visual></toast>")
  $e=$x.GetElementsByTagName("text")
  $e.Item(0).AppendChild($x.CreateTextNode($t)) > $null
  $e.Item(1).AppendChild($x.CreateTextNode($m)) > $null
  $N::CreateToastNotifier($id).Show([Windows.UI.Notifications.ToastNotification]::new($x))
}'
  detach powershell.exe -NoProfile -NonInteractive -Command "$ps"
}

notify_macos() {
  detach osascript -e 'on run argv' \
    -e 'display notification (item 2 of argv) with title (item 1 of argv)' \
    -e 'end run' "$1" "$2"
}

notify_linux() { detach notify-send -a "Claude Code" "$1" "$2"; }

notify_bell() { { printf '\a' > /dev/tty; } 2>/dev/null || true; }

send() { "notify_$1" "$2" "$3"; }

# Value of a top-level string field in the hook's JSON input.
json_field() {
  printf '%s' "$2" | sed -n "s/.*\"$1\"[[:space:]]*:[[:space:]]*\"\\([^\"]*\\)\".*/\\1/p" | head -n 1
}

case "${1:-}" in
  -h|--help) usage; exit 0 ;;
  --which) backend_for "${AIXLPER_NOTIFY:-off}"; exit 0 ;;
  --test)
    b="$(backend_for "${AIXLPER_NOTIFY:-off}")"
    [ "$b" = off ] && b="$(detect)"
    echo "notifier: $b"
    send "$b" "🦔 HOLD IT!" "Test notification from notify.sh"
    exit 0 ;;
  "") ;;
  *) echo "error: unknown argument: $1 (see --help)" >&2; exit 1 ;;
esac

backend="$(backend_for "${AIXLPER_NOTIFY:-off}")"
[ "$backend" = off ] && exit 0

input="$(cat 2>/dev/null || true)"
event="$(json_field hook_event_name "$input")"
events=",$(printf '%s' "${AIXLPER_NOTIFY_EVENTS:-Notification,Stop}" | tr ' ' ','),"
case "$events" in *",$event,"*) ;; *) exit 0 ;; esac

cwd="$(json_field cwd "$input")"
project="$(basename "${CLAUDE_PROJECT_DIR:-${cwd:-$PWD}}")"
case "$event" in
  Notification) msg="$(json_field message "$input")"; msg="${msg:-Claude needs you}"
                court="🦔 NOT SO FAST!" ;;
  Stop) msg="Claude has finished"; court="⚖️ Court adjourned." ;;
  *) msg="$event"; court="⚖️ $event" ;;
esac

if [ "${AIXLPER_NO_COURT:-0}" = "1" ]; then
  send "$backend" "Claude Code: $project" "$msg"
else
  send "$backend" "$court" "$project: $msg"
fi
exit 0
