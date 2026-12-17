<!--
  File:    frontend/CLAUDE.md
  Project: AI Unit Test Generator
  Purpose: Instructions for Claude Code when working on the React GUI.
-->

# Frontend (React + TypeScript GUI)

React 18 + TypeScript + Vite 5, CodeMirror (`@uiw/react-codemirror`, `@codemirror/lang-cpp`) for code views and
`lucide-react` for icons. There is no router, state library or test framework.

## How it talks to the backend

- **All backend calls go through `src/api.ts`.** It waits for the `pywebviewready` event and calls
  `window.pywebview.api.request(method, url, body)`. Never use `fetch`/`axios` or a hard-coded host. The app
  has no HTTP API on the network.
- Add new endpoints as methods on the `api` object in `api.ts`, and add their response types in `src/types.ts`.
  Keep those types in step with the Python route return values.
- Errors arrive as thrown `Error(detail)`, where `detail` is the backend's message. Show it to the user as it is.
- Native dialogs (folder picker) are bridge methods too: `pick_folder`, defined on `Bridge` in `../run.py`.

## Structure

- `src/App.tsx` holds the application state (project, option, commits, target list, goals, model, job) and
  switches between workspace, progress view and preview page.
- `src/components/`: one panel or page per file. Shared small widgets are in `ui.tsx`. The in-app user guide is
  `UserGuide.tsx`. Update it along with README.md when user-visible behaviour changes.
- Small preferences (model choice, settings) persist in `localStorage`. pywebview keeps it between starts.
- **Columns are resizable on every page** (`components/Splitter.tsx`). A new column layout gets a `<Splitter>` at each
  column border and a `useColumns(name, minWidths)` hook. In a CSS grid the splitter is its own track between the
  columns (`col 10px col ...`, no column `gap`), because `gridColumns` reads every other track. Dragging changes only
  the two neighbouring columns.
- Column widths are kept **in memory only**, by the user's choice: they survive page jumps but not a restart, and
  `forgetColumnWidths()` resets them when another project is opened. Don't move them to `localStorage`. Other layout
  state (collapsed sections, the preview's hidden summary) uses `useLayoutState` from the same file for the same reason.
- **Collapsible columns** (the preview page): `useColumns` also returns `collapsed`, `canCollapse(i)` and
  `setCollapsed(i, on)`. Put a `<CollapseButton>` at the end of the column's header, render a `<CollapsedStrip>` in
  its place while collapsed and hide the section with the `folded` class instead of unmounting it (an editor keeps its
  undo history). Pass the stylesheet's default flex factors as `useColumns`' `defaults`, so a collapse before any drag
  keeps the default proportions. The preview's three columns always stay side by side: don't add a media query that
  stacks them.
- Don't use `calc(% ± px)` for table column widths: Chrome treats it as `auto`. The diff table measures its width
  with a ResizeObserver and sets px widths instead.

## Build — `dist/` is committed

- `run.py` loads `frontend/dist/index.html`, and end users don't have Node.js. **After changing anything in
  `src/`, run `npm run build`** (it runs `tsc --noEmit` first, so type errors fail the build). Commit the new
  `dist/` files and the removal of the old hashed `dist/assets/index-*.js/css` files.
- For live editing: `npm run dev` (port 5173, strict), then `python run.py --dev http://localhost:5173 --debug`
  from the project folder. Opening the Vite URL in a normal browser won't work, because there is no bridge there.
