# IDE Adapter Protocol Reference (v0.1.6)

## Table of Contents
1. [Handshake](#handshake)
2. [Request format](#request-format)
3. [Response format](#response-format)
4. [Error codes](#error-codes)
5. [Topic reference](#topic-reference)

---

## Handshake

**Send** (first message after connecting):
```json
{ "type": "handshake", "token": "<auth-token-if-required>" }
```

**Receive**:
```json
{
  "type": "handshake",
  "version": "0.1.6",
  "authRequired": true,
  "capabilities": ["/app/vscode/edit/find", "..."],
  "workspaces": ["/absolute/path/to/project"]
}
```
If `authRequired: true`, the `token` field in the handshake request is mandatory (from `.vscode/settings.json` → `idea.server.authToken`).

---

## Request format

```json
{
  "topic": "/app/vscode/{category}/{action}",
  "requestId": "<uuid-v4>",
  "params": { ... }
}
```

## Response format

**Success**: `{ "topic": "...", "requestId": "...", "result": { ... } }`
**Error**: `{ "topic": "...", "requestId": "...", "error": { "code": "...", "message": "..." } }`

## Error codes

| Code | Meaning |
|------|---------|
| `PARSE_ERROR` | Invalid JSON or message structure |
| `INVALID_REQUEST` | Missing topic/requestId/required params |
| `UNKNOWN_TOPIC` | Unregistered topic |
| `HANDLER_ERROR` | Internal handler error |
| `UNAUTHORIZED` | Bad/missing auth token (handshake only) |
| `CONNECTION_FAILED` | Could not connect to server (client-side) |

---

## Topic reference

### `/app/vscode/edit/find` — Search text in workspace

**Params**: `pattern`* (string), `include` (glob), `exclude` (glob), `isRegex` (bool), `isCaseSensitive` (bool)

**Result**:
```json
{
  "matches": [{ "filePath": "/abs/path", "line": 0, "character": 0, "lineText": "..." }],
  "totalCount": 1
}
```

---

### `/app/vscode/edit/replace` — Replace text in workspace

**Params**: `pattern`* (string), `replacement`* (string), `include` (glob), `exclude` (glob), `isRegex` (bool), `isCaseSensitive` (bool)

**Result**: `{ "replacedCount": 5, "affectedFiles": ["/abs/path/file.ts"] }`

---

### `/app/vscode/nav/definition` — Go to definition

**Params**: `filePath`* (abs path), `line`* (0-indexed), `character`* (0-indexed)

**Result**:
```json
{
  "locations": [{
    "filePath": "...", "line": 0, "character": 0,
    "endLine": 25, "endCharacter": 1,
    "code": "export function myFn(...) { ... }"
  }]
}
```

---

### `/app/vscode/nav/references` — Find all references

**Params**: `filePath`* (abs path), `line`* (0-indexed), `character`* (0-indexed), `includeDeclaration` (bool, default true)

**Result**:
```json
{
  "locations": [{ "filePath": "...", "line": 0, "character": 0, "endLine": 0, "endCharacter": 20 }],
  "totalCount": 1
}
```

---

### `/app/vscode/diag/list` — Get diagnostics (errors/warnings)

**Params**: `filePath` (string or string[], abs or relative), `severity` ("error"|"warning"|"information"|"hint"|"all", default "all")

- With `filePath`: opens file in editor and waits ~1.5s for language server analysis
- Without `filePath`: returns all currently known diagnostics

**Result**:
```json
{
  "diagnostics": [{
    "filePath": "...", "line": 0, "character": 0, "endLine": 0, "endCharacter": 20,
    "severity": "error",
    "message": "Type 'string' is not assignable to type 'number'.",
    "source": "ts", "code": "2322"
  }],
  "totalCount": 1
}
```

---

### `/app/vscode/nav/symbols` — List document symbols

**Params**: `filePath`* (abs path), `query` (string, case-insensitive partial match)

**Result**:
```json
{
  "symbols": [{
    "name": "IHandler", "kind": "interface",
    "line": 4, "character": 0, "endLine": 6, "endCharacter": 1,
    "selectionLine": 4, "selectionCharacter": 17,
    "containerName": null
  }],
  "totalCount": 1
}
```

---

### `/app/vscode/fs/findFiles` — Find files by name keyword

**Params**: `query`* (string, case-insensitive), `include` (glob), `exclude` (glob), `maxResults` (number, default 100)

**Result**:
```json
{
  "files": [{ "fileName": "Handler.ts", "filePath": "/abs/path/...", "relativePath": "src/..." }],
  "totalCount": 1
}
```

---

### `/app/vscode/history/list` — Git commit history for a file

**Params**: `filePath`* (abs or relative), `maxCount` (number, default 20)

**Result**:
```json
{
  "entries": [{
    "index": 1, "hash": "abc1234...", "shortHash": "abc1234",
    "message": "feat: add handler", "authorName": "user", "authorEmail": "...",
    "authorDate": "2026-03-02T10:00:00.000Z"
  }],
  "totalCount": 1
}
```
`index`: 1=HEAD, 2=HEAD~1, N=HEAD~(N-1) — use as `fromIndex`/`toIndex` in diff/rollback.

---

### `/app/vscode/history/diff` — Git unified diff between two versions

**Index method** (recommended):
- `fromIndex=0`: working tree; `fromIndex=1`: HEAD; `fromIndex=N`: HEAD~(N-1)
- `fromIndex=0` only supports `toIndex=1` (HEAD)

**Params**: `filePath`* , then either:
- `fromIndex` + `toIndex` (both omitted → working tree vs HEAD)
- `fromRef` + `toRef` (git hashes/branch names)

**Result**: `{ "diff": "--- a/...\n+++ b/...\n@@...", "fromRef": "working-tree", "toRef": "HEAD" }`

---

### `/app/vscode/history/rollback` — Restore file to a git commit

**Params**: `filePath`* (abs or relative), `toIndex`* (≥1; 1=HEAD, 2=HEAD~1, N=HEAD~(N-1))

**Result**: `{ "filePath": "/abs/path/...", "toRef": "HEAD~1", "restoredIndex": 2 }`

---

### `/app/vscode/localhistory/list` — VS Code local save history

Lists VS Code's automatic snapshots (saved to `AppData/Code/User/History/`). Useful for changes between commits.

**Params**: `filePath`* (abs or relative)

**Result**:
```json
{
  "entries": [{
    "id": "IOCb.ts", "timestamp": 1724587051951,
    "timestampLabel": "2024-08-25 10:17:31",
    "source": "Workspace Edit"
  }],
  "totalCount": 1
}
```

---

### `/app/vscode/localhistory/diff` — Diff between local save snapshots

**Params**: `filePath`*, `fromId` (snapshot ID from list, omit = current file), `toId` (snapshot ID, omit = current file)
Both cannot be omitted → `INVALID_REQUEST`.

**Result**: `{ "diff": "...", "fromLabel": "2024-08-24 09:00:00", "toLabel": "2024-08-25 10:17:31" }`

---

### `/app/vscode/localhistory/rollback` — Restore to local save snapshot

**Params**: `filePath`*, `toId`* (snapshot ID from list)

**Result**: `{ "filePath": "/abs/path/...", "restoredId": "BfNB.ts", "restoredLabel": "2024-08-24 09:00:00" }`
