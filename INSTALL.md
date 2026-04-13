# Installing Cue into Your Project

There are **three ways** to add Cue to your project:

---

## Method 1: Ask Cursor (Recommended)

With Cue cloned to your workspace, simply tell Cursor:

```
"Add Cue into my project [project-name]"
```

The Cue system will:
1. Detect your project location
2. Copy the necessary files
3. Create a project-specific configuration
4. Tell you what dependencies to install

---

## Method 2: Run Install Script

From the Cue project directory:

```bash
# Install everything (docs + core framework)
npm run install-to -- /path/to/your/project

# Install docs only (you'll build your own components)
npm run install-to -- /path/to/your/project --no-core
```

---

## Method 3: Manual Copy

Copy these directories to your project:

```bash
# Required: The "brain" - agents, standards, templates
cp -r docs/_ai_system/ /your/project/docs/_ai_system/

# Required: The supervisor
cp .cursorrules /your/project/.cursorrules

# Optional: UI framework (if using React)
cp -r src/_cue_core/ /your/project/src/_cue_core/
```

Then create empty directories:
```bash
mkdir -p /your/project/docs/plans/active
mkdir -p /your/project/docs/plans/archive
mkdir -p /your/project/docs/features/assets
```

---

## Required Dependencies

After installation, add these dependencies to your project:

### Core (Required)
```bash
npm install react react-dom framer-motion
```

### Development (Required)
```bash
npm install -D typescript @playwright/test
```

### Optional (for Storybook)
```bash
npm install -D @storybook/react @storybook/react-vite storybook
```

### Full package.json additions:
```json
{
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "framer-motion": "^10.16.0"
  },
  "devDependencies": {
    "typescript": "^5.3.0",
    "@playwright/test": "^1.40.0",
    "@storybook/react": "^7.6.0",
    "@storybook/react-vite": "^7.6.0",
    "storybook": "^7.6.0"
  }
}
```

---

## Post-Installation

1. **Customize your tech stack:**
   Edit `docs/_ai_system/standards/project-profile.md`

2. **Register your modules:**
   Edit `src/cue.config.ts` (if using core framework)

3. **Start building:**
   In Cursor, say: `"Start implementing [feature-name]"`

---

## Verifying Installation

Check that these files exist:
- `.cursorrules` - The supervisor
- `docs/_ai_system/README.md` - System manifesto
- `docs/_ai_system/agents/` - 7 agent files
- `docs/_ai_system/standards/` - 4 standard files

Open `docs/_ai_system/system-diagram.md` and press `Cmd+Shift+V` to see the architecture diagram rendered.
