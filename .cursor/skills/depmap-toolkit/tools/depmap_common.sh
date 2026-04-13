# Shared helpers for depmap-toolkit scripts (source from repo root or skill tools dir).

depmap_detect_lang() {
  local r="$1"
  local pf=""
  [[ -f "$r/project-profile.md" ]] && pf="$r/project-profile.md"
  [[ -z "$pf" && -f "$r/profile.md" ]] && pf="$r/profile.md"

  # Priority 1: profile file keywords
  if [[ -n "$pf" ]]; then
    if grep -qiE 'Language:.*Python|\*\*Language:\*\*.*Python' "$pf"; then
      echo python
      return
    fi
    if grep -qiE 'Language:.*TypeScript|\*\*Language:\*\*.*TypeScript|React 18|Vite|\.tsx' "$pf"; then
      echo typescript
      return
    fi
    if grep -qiE 'Angular|NgModule|NgRx|DesignSystem|\.component\.ts' "$pf"; then
      echo typescript
      return
    fi
    if grep -qiE 'FastAPI|Django|Flask|pytest|import-linter' "$pf" && ! grep -qiE 'TypeScript|React 18|Angular' "$pf"; then
      echo python
      return
    fi
  fi

  # Priority 2: marker files
  if [[ -f "$r/angular.json" ]]; then
    echo typescript
    return
  fi
  if [[ -f "$r/package.json" ]]; then
    echo typescript
    return
  fi
  if [[ -f "$r/pyproject.toml" ]]; then
    echo python
    return
  fi

  # Priority 3: heuristic fallback — requirements.txt or .py files in src/
  if [[ -f "$r/requirements.txt" ]]; then
    echo python
    return
  fi
  if compgen -G "$r/src/**/*.py" >/dev/null 2>&1 || compgen -G "$r/src/*.py" >/dev/null 2>&1; then
    echo python
    return
  fi

  echo unknown
}

depmap_src_dir() {
  local r="$1"
  if [[ -d "$r/src" ]]; then
    echo "src"
  else
    echo "."
  fi
}

# Pre-flight: verify dependency-cruiser can resolve TypeScript in the project.
# npx --yes installs to a temp cache that cannot see the project's node_modules,
# so TypeScript transpiling silently fails (0 modules, exit 0).
depmap_check_depcruise_ts() {
  local r="$1"
  if (cd "$r" && npx --no dependency-cruiser --version >/dev/null 2>&1); then
    return 0
  fi
  echo "depmap: dependency-cruiser is not installed locally in $r." >&2
  echo "  npx --yes installs to a temp dir that cannot see the project's TypeScript." >&2
  echo "  Install locally: npm install --save-dev dependency-cruiser" >&2
  echo "  (You can uninstall after scanning.)" >&2
  return 1
}
