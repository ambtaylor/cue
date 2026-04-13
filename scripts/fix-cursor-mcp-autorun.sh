#!/usr/bin/env bash
# Patches Cursor's state.vscdb to enable MCP auto-run (sequential-thinking)
# after a Cursor IDE update resets fullAutoRun to false.
#
# Usage: quit Cursor, then run:  bash cue/scripts/fix-cursor-mcp-autorun.sh
set -euo pipefail

ROOT="$HOME/Library/Application Support/Cursor"
STAMP=$(date +%Y%m%d-%H%M%S)
KEY='src.vs.platform.reactivestorage.browser.reactiveStorageServiceImpl.persistentStorage.applicationUser'

find "$ROOT/User" "$ROOT/User/globalStorage" "$ROOT/User/profiles" \
  -type f -name state.vscdb -print0 2>/dev/null | while IFS= read -r -d '' DB; do

  echo "=== Patching: $DB ==="
  cp "$DB" "$DB.bak.$STAMP" || true

  /usr/bin/sqlite3 "$DB" "PRAGMA busy_timeout=5000; BEGIN;

    -- Top-level flags
    UPDATE ItemTable SET value=json_set(value,
      '\$.shouldAutoContinueToolCall', 1,
      '\$.yoloMcpToolsDisabled', 0,
      '\$.isAutoApplyEnabled', 1
    ) WHERE key='$KEY' AND json_valid(value);

    -- composerState flags + modes4 Agent (0) and Triage (3)
    UPDATE ItemTable SET value=json_set(value,
      '\$.composerState.useYoloMode', 0,
      '\$.composerState.shouldAutoContinueToolCall', 1,
      '\$.composerState.yoloMcpToolsDisabled', 0,
      '\$.composerState.isAutoApplyEnabled', 1,
      '\$.composerState.modes4[0].autoRun', 1,
      '\$.composerState.modes4[0].fullAutoRun', 1,
      '\$.composerState.modes4[3].autoRun', 1,
      '\$.composerState.modes4[3].fullAutoRun', 1
    ) WHERE key='$KEY' AND json_valid(value);

    -- Enable MCP if disabled
    UPDATE ItemTable SET value=REPLACE(value,'\"mcpEnabled\": false','\"mcpEnabled\": true')
      WHERE key='$KEY' AND value LIKE '%\"mcpEnabled\": false%';

    COMMIT;";

  echo "--- Verification ---"
  /usr/bin/sqlite3 -readonly "$DB" "
    SELECT
      'shouldAutoContinueToolCall=' || json_extract(value,'\$.composerState.shouldAutoContinueToolCall'),
      'yoloMcpToolsDisabled='      || json_extract(value,'\$.composerState.yoloMcpToolsDisabled'),
      'isAutoApplyEnabled='         || json_extract(value,'\$.composerState.isAutoApplyEnabled'),
      'modes4[0].autoRun='          || json_extract(value,'\$.composerState.modes4[0].autoRun'),
      'modes4[0].fullAutoRun='      || json_extract(value,'\$.composerState.modes4[0].fullAutoRun'),
      'modes4[3].autoRun='          || json_extract(value,'\$.composerState.modes4[3].autoRun'),
      'modes4[3].fullAutoRun='      || json_extract(value,'\$.composerState.modes4[3].fullAutoRun')
    FROM ItemTable WHERE key='$KEY';
  "
  echo ""
done

echo "Done. Restart Cursor and verify sequential-thinking runs without approval prompts."
